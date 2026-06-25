"""
LangGraph node functions for the analytics pipeline.
Each node takes the full state and returns a partial update dict.
"""

import json
from graph.state import AnalyticsState
from tools.validator_tool import validate_question
from tools.genie_tool import databricks_genie_query
from tools.chart_tool import generate_chart
from tools.summary_tool import summarize_results


def validate_node(state: AnalyticsState) -> dict:
    """Validate the user question for safety and domain relevance."""
    result_str = validate_question.invoke({"question": state["user_question"]})
    result = json.loads(result_str)

    if not result["is_valid"]:
        intent = "unsafe" if not result["safety_passed"] else "out_of_scope"
        return {
            "is_valid": False,
            "intent": intent,
            "validation_message": result["rejection_reason"] or "Question is not valid.",
            "matched_keywords": result.get("matched_keywords", []),
            "warnings": result.get("warnings", []),
            "current_node": "validate",
        }

    return {
        "is_valid": True,
        "validation_message": "",
        "matched_keywords": result.get("matched_keywords", []),
        "warnings": result.get("warnings", []),
        "current_node": "validate",
    }


def classify_intent_node(state: AnalyticsState) -> dict:
    """Classify the user question into an intent category."""
    q = state["user_question"].lower()

    # Simple keyword-based classification (can be upgraded to LLM-based)
    summary_signals = ["summarize", "summary", "explain", "insight", "what does this mean",
                       "interpret", "narrative", "brief"]
    analytics_signals = ["how many", "what is", "show me", "list", "top", "average",
                         "total", "compare", "which", "trend", "rate", "count",
                         "distribution", "percentage", "by state", "by plan",
                         "monthly", "quarterly", "highest", "lowest"]

    is_summary = any(s in q for s in summary_signals)
    is_analytics = any(s in q for s in analytics_signals)

    # Default to analytics; only pure summary requests skip Genie
    if is_summary and not is_analytics:
        intent = "summary_only"
    else:
        intent = "analytics"

    return {
        "intent": intent,
        "current_node": "classify_intent",
    }


def genie_query_node(state: AnalyticsState) -> dict:
    """Send the question to Databricks Genie and retrieve results."""
    result_str = databricks_genie_query.invoke({
        "question": state["user_question"],
        "conversation_id": state.get("conversation_id", ""),
    })
    result = json.loads(result_str)

    if result.get("error"):
        return {
            "genie_status": result["status"],
            "error": result["error"],
            "genie_sql": "",
            "genie_description": "",
            "genie_data": [],
            "genie_columns": [],
            "genie_row_count": 0,
            "conversation_id": result.get("conversation_id", ""),
            "current_node": "genie_query",
        }

    return {
        "genie_status": result["status"],
        "genie_sql": result.get("sql", ""),
        "genie_description": result.get("description", ""),
        "genie_data": result.get("data", []),
        "genie_columns": result.get("columns", []),
        "genie_row_count": result.get("row_count", 0),
        "conversation_id": result.get("conversation_id", ""),
        "error": None,
        "current_node": "genie_query",
    }


def chart_node(state: AnalyticsState) -> dict:
    """Generate a chart from Genie query results."""
    data = state.get("genie_data", [])
    if not data:
        return {
            "chart_json": None,
            "chart_type": "",
            "current_node": "chart",
        }

    result_str = generate_chart.invoke({
        "data_json": json.dumps(data, default=str),
        "question": state["user_question"],
        "chart_type": "",
    })
    result = json.loads(result_str)

    return {
        "chart_json": result.get("chart_json"),
        "chart_type": result.get("chart_type", ""),
        "current_node": "chart",
    }


def summary_node(state: AnalyticsState) -> dict:
    """Generate a narrative summary of the results."""
    data = state.get("genie_data", [])
    sql = state.get("genie_sql", "")

    if not data and not sql:
        return {
            "narrative": "No data available to summarize.",
            "current_node": "summary",
        }

    result_str = summarize_results.invoke({
        "question": state["user_question"],
        "sql": sql,
        "data_json": json.dumps(data, default=str),
        "row_count": state.get("genie_row_count", 0),
    })
    result = json.loads(result_str)

    return {
        "narrative": result.get("summary", "") or result.get("error", "Could not generate summary."),
        "current_node": "summary",
    }


def rejection_node(state: AnalyticsState) -> dict:
    """Handle rejected/invalid questions with a user-friendly message."""
    intent = state.get("intent", "out_of_scope")
    msg = state.get("validation_message", "")

    if intent == "unsafe":
        narrative = f"I can't process this request. {msg}"
    else:
        narrative = (
            f"This question doesn't appear to be about healthcare insurance analytics. {msg}\n\n"
            "Try asking about:\n"
            "- Claims (e.g., 'What is the denial rate by reason?')\n"
            "- Members (e.g., 'How many members are in each plan type?')\n"
            "- Pharmacy (e.g., 'What are the top drugs by spend?')\n"
            "- Authorizations (e.g., 'What is the approval rate by service type?')\n"
            "- Financials (e.g., 'What is the premium collection rate?')"
        )

    return {
        "narrative": narrative,
        "current_node": "rejection",
    }
