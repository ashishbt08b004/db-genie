"""
Compiled LangGraph analytics pipeline.

Graph structure:
    START -> validate -> classify_intent -> genie_query -> [chart + summary] -> END
                │                                              │
                └──> rejection -> END                   error_response -> END
"""

from typing import Optional
from langgraph.graph import StateGraph, START, END

from graph.state import AnalyticsState
from graph.nodes import (
    validate_node,
    classify_intent_node,
    genie_query_node,
    chart_node,
    summary_node,
    rejection_node,
)
from graph.edges import (
    route_after_validation,
    route_after_intent,
    route_after_genie,
)


def _error_response_node(state: AnalyticsState) -> dict:
    """Handle Genie query errors gracefully."""
    error = state.get("error", "Unknown error")
    return {
        "narrative": (
            f"The analytics query encountered an error: {error}\n\n"
            "This could be due to:\n"
            "- Databricks Genie Space not being configured\n"
            "- Network connectivity issues\n"
            "- Query timeout\n\n"
            "Please try rephrasing your question or check the Databricks connection."
        ),
        "current_node": "error_response",
    }


def _summary_only_node(state: AnalyticsState) -> dict:
    """Handle cases where Genie returned no data rows."""
    desc = state.get("genie_description", "")
    sql = state.get("genie_sql", "")
    narrative = desc if desc else "The query executed but returned no data rows."
    if sql:
        narrative += f"\n\nGenerated SQL:\n```sql\n{sql}\n```"
    return {
        "narrative": narrative,
        "current_node": "summary_only",
    }


def create_pipeline() -> StateGraph:
    """Build and compile the analytics LangGraph pipeline."""

    builder = StateGraph(AnalyticsState)

    # ─── Add nodes ───
    builder.add_node("validate", validate_node)
    builder.add_node("classify_intent", classify_intent_node)
    builder.add_node("genie_query", genie_query_node)
    builder.add_node("chart", chart_node)
    builder.add_node("summary", summary_node)
    builder.add_node("rejection", rejection_node)
    builder.add_node("error_response", _error_response_node)
    builder.add_node("summary_only", _summary_only_node)

    # ─── Edges ───

    # Entry point
    builder.add_edge(START, "validate")

    # After validation: proceed or reject
    builder.add_conditional_edges(
        "validate",
        route_after_validation,
        {
            "classify_intent": "classify_intent",
            "rejection": "rejection",
        },
    )

    # After intent classification: query Genie or reject
    builder.add_conditional_edges(
        "classify_intent",
        route_after_intent,
        {
            "genie_query": "genie_query",
            "summary": "genie_query",  # summary also needs Genie data
            "rejection": "rejection",
        },
    )

    # After Genie: chart+summary, summary only, or error
    builder.add_conditional_edges(
        "genie_query",
        route_after_genie,
        {
            "chart_and_summary": "chart",
            "summary_only": "summary_only",
            "error_response": "error_response",
        },
    )

    # Chart leads to summary
    builder.add_edge("chart", "summary")

    # Terminal edges
    builder.add_edge("summary", END)
    builder.add_edge("summary_only", END)
    builder.add_edge("rejection", END)
    builder.add_edge("error_response", END)

    return builder.compile()


# ─── Convenience runner ───

_pipeline = None


def get_pipeline():
    """Get or create the singleton pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = create_pipeline()
    return _pipeline


def run_question(
    question: str,
    conversation_id: str = "",
) -> AnalyticsState:
    """Run a question through the full analytics pipeline.

    Args:
        question: Natural language analytics question.
        conversation_id: Optional Genie conversation ID for follow-ups.

    Returns:
        Final state dict with all results.
    """
    pipeline = get_pipeline()

    initial_state: AnalyticsState = {
        "user_question": question,
        "intent": "",
        "is_valid": True,
        "validation_message": "",
        "matched_keywords": [],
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
        "error": None,
        "current_node": "",
    }

    return pipeline.invoke(initial_state)
