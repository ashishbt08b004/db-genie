"""
Analytics Pipeline Skill.
Reusable LangGraph pipeline for NL-to-analytics with pluggable tools and data sources.

Usage:
    from skills.analytics_pipeline import AnalyticsPipeline, PipelineConfig
    from skills.genie_connector import GenieConnector

    genie = GenieConnector(host=..., token=..., space_id=...)
    config = PipelineConfig(
        genie=genie,
        llm_provider="anthropic",
        llm_model="claude-sonnet-4-20250514",
        api_key="sk-ant-...",
        domain_keywords=["sales", "revenue", "customer"],
    )
    pipeline = AnalyticsPipeline(config)
    result = pipeline.run("What are the top 10 customers by revenue?")
"""

import json
from typing import Optional
from dataclasses import dataclass, field
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage, HumanMessage

from skills.genie_connector import GenieConnector


# ─── State ───

class PipelineState(TypedDict):
    user_question: str
    intent: str
    is_valid: bool
    validation_message: str
    warnings: list[str]
    genie_status: str
    genie_sql: str
    genie_description: str
    genie_data: list[dict]
    genie_columns: list[str]
    genie_row_count: int
    conversation_id: str
    chart_json: Optional[str]
    chart_type: str
    narrative: str
    text_summary: str
    error: Optional[str]


# ─── Config ───

@dataclass
class PipelineConfig:
    """Configuration for building an analytics pipeline."""
    genie: GenieConnector
    llm_provider: str = "anthropic"
    llm_model: str = "claude-sonnet-4-20250514"
    api_key: str = ""
    domain_keywords: list[str] = field(default_factory=list)
    blocked_patterns: list[str] = field(default_factory=lambda: [
        r"\bssn\b", r"\bsocial\s*security\b", r"\bpassword\b",
        r"\bdrop\s+table\b", r"\bdelete\s+from\b", r"\btruncate\b",
    ])
    out_of_scope_hints: list[str] = field(default_factory=lambda: [
        "weather", "stock price", "sports", "recipe",
    ])
    summary_system_prompt: str = (
        "You are a data analytics expert. Given query results, provide a concise "
        "executive summary in 3-5 sentences. Include specific numbers and percentages. "
        "Note trends, outliers, or areas of concern."
    )
    chart_theme: str = "plotly_white"
    max_chart_rows: int = 500


# ─── LLM Factory ───

def _create_llm(config: PipelineConfig) -> BaseChatModel:
    if config.llm_provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=config.llm_model, api_key=config.api_key, max_tokens=1024, temperature=0.3)
    elif config.llm_provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=config.llm_model, api_key=config.api_key, temperature=0.3)
    else:
        from langchain_community.chat_models import ChatDatabricks
        return ChatDatabricks(endpoint=config.llm_model, temperature=0.3)


# ─── Node Functions ───

def _make_validate_node(config: PipelineConfig):
    import re
    def validate(state: PipelineState) -> dict:
        q = state["user_question"].lower()
        # Safety check
        for pattern in config.blocked_patterns:
            if re.search(pattern, q):
                return {"is_valid": False, "intent": "unsafe",
                        "validation_message": "Blocked by safety guardrails."}
        # Out of scope
        for hint in config.out_of_scope_hints:
            if hint in q:
                return {"is_valid": False, "intent": "out_of_scope",
                        "validation_message": f"Question about '{hint}' is outside the analytics domain."}
        return {"is_valid": True, "validation_message": "", "warnings": []}
    return validate


def _make_classify_node(config: PipelineConfig):
    def classify(state: PipelineState) -> dict:
        q = state["user_question"].lower()
        summary_signals = ["summarize", "summary", "explain", "insight"]
        analytics_signals = ["how many", "what is", "show me", "top", "average",
                            "total", "compare", "trend", "rate", "count"]
        is_summary = any(s in q for s in summary_signals)
        is_analytics = any(s in q for s in analytics_signals)
        intent = "summary_only" if is_summary and not is_analytics else "analytics"
        return {"intent": intent}
    return classify


def _make_genie_node(config: PipelineConfig):
    def genie_query(state: PipelineState) -> dict:
        result = config.genie.ask(
            state["user_question"],
            state.get("conversation_id", ""),
        )
        if result.error:
            return {
                "genie_status": result.status, "error": result.error,
                "genie_sql": "", "genie_data": [], "genie_columns": [],
                "genie_row_count": 0, "genie_description": "",
                "conversation_id": result.conversation_id,
                "text_summary": result.text_summary,
            }
        return {
            "genie_status": result.status, "genie_sql": result.sql,
            "genie_description": result.description,
            "genie_data": result.data.to_dict(orient="records") if result.data is not None else [],
            "genie_columns": result.columns,
            "genie_row_count": result.row_count,
            "conversation_id": result.conversation_id,
            "text_summary": result.text_summary,
            "error": None,
        }
    return genie_query


def _make_chart_node(config: PipelineConfig):
    def chart(state: PipelineState) -> dict:
        data = state.get("genie_data", [])
        if not data:
            return {"chart_json": None, "chart_type": ""}
        try:
            from tools.chart_tool import generate_chart
            result_str = generate_chart.invoke({
                "data_json": json.dumps(data, default=str),
                "question": state["user_question"],
                "chart_type": "",
            })
            result = json.loads(result_str)
            return {"chart_json": result.get("chart_json"), "chart_type": result.get("chart_type", "")}
        except ImportError:
            return {"chart_json": None, "chart_type": ""}
    return chart


def _make_summary_node(config: PipelineConfig):
    llm = _create_llm(config)
    def summary(state: PipelineState) -> dict:
        # If Genie already provided a text summary, use it
        text_summary = state.get("text_summary", "")
        data = state.get("genie_data", [])
        sql = state.get("genie_sql", "")

        if not data and not sql:
            return {"narrative": text_summary or "No data available to summarize."}

        preview = data[:50]
        user_msg = (
            f"Question: {state['user_question']}\n\n"
            f"SQL:\n```sql\n{sql}\n```\n\n"
            f"Rows: {state.get('genie_row_count', 0)}\n\n"
            f"Data (first {len(preview)} rows):\n{json.dumps(preview, indent=2, default=str)}\n\n"
            f"Provide a concise executive summary."
        )
        try:
            response = llm.invoke([
                SystemMessage(content=config.summary_system_prompt),
                HumanMessage(content=user_msg),
            ])
            return {"narrative": response.content}
        except Exception as e:
            return {"narrative": text_summary or f"Summary generation failed: {e}"}
    return summary


def _rejection_node(state: PipelineState) -> dict:
    msg = state.get("validation_message", "Question not supported.")
    return {"narrative": f"Cannot process this request. {msg}"}


def _error_node(state: PipelineState) -> dict:
    return {"narrative": f"Query error: {state.get('error', 'Unknown')}. Try again or rephrase."}


def _summary_only_node(state: PipelineState) -> dict:
    desc = state.get("genie_description", "")
    text_summary = state.get("text_summary", "")
    sql = state.get("genie_sql", "")
    narrative = text_summary or desc or "Query returned no data."
    if sql:
        narrative += f"\n\n**SQL:**\n```sql\n{sql}\n```"
    return {"narrative": narrative}


# ─── Routing ───

def _route_after_validation(state):
    return "classify" if state.get("is_valid") else "rejection"

def _route_after_genie(state):
    if state.get("error"):
        return "error_response"
    if not state.get("genie_data"):
        return "summary_only"
    return "chart"


# ─── Pipeline Builder ───

class AnalyticsPipeline:
    """
    Reusable LangGraph analytics pipeline.
    Parameterized via PipelineConfig for any Genie Space / domain.
    """

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.graph = self._build(config)

    @staticmethod
    def _build(config: PipelineConfig):
        builder = StateGraph(PipelineState)

        builder.add_node("validate", _make_validate_node(config))
        builder.add_node("classify", _make_classify_node(config))
        builder.add_node("genie_query", _make_genie_node(config))
        builder.add_node("chart", _make_chart_node(config))
        builder.add_node("summary", _make_summary_node(config))
        builder.add_node("rejection", _rejection_node)
        builder.add_node("error_response", _error_node)
        builder.add_node("summary_only", _summary_only_node)

        builder.add_edge(START, "validate")
        builder.add_conditional_edges("validate", _route_after_validation,
                                       {"classify": "classify", "rejection": "rejection"})
        builder.add_edge("classify", "genie_query")
        builder.add_conditional_edges("genie_query", _route_after_genie,
                                       {"chart": "chart", "summary_only": "summary_only",
                                        "error_response": "error_response"})
        builder.add_edge("chart", "summary")
        builder.add_edge("summary", END)
        builder.add_edge("summary_only", END)
        builder.add_edge("rejection", END)
        builder.add_edge("error_response", END)

        return builder.compile()

    def run(self, question: str, conversation_id: str = "") -> PipelineState:
        """Run a question through the full pipeline."""
        initial: PipelineState = {
            "user_question": question,
            "intent": "",
            "is_valid": True,
            "validation_message": "",
            "warnings": [],
            "genie_status": "",
            "genie_sql": "",
            "genie_description": "",
            "genie_data": [],
            "genie_columns": [],
            "genie_row_count": 0,
            "conversation_id": conversation_id,
            "chart_json": None,
            "chart_type": "",
            "narrative": "",
            "text_summary": "",
            "error": None,
        }
        return self.graph.invoke(initial)
