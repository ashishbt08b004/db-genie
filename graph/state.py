"""
LangGraph state definition for the analytics pipeline.
"""

from typing import Optional
from typing_extensions import TypedDict


class AnalyticsState(TypedDict):
    """Full state flowing through the analytics graph."""

    # ─── Input ───
    user_question: str

    # ─── Intent Classification ───
    intent: str               # "analytics" | "summary_only" | "out_of_scope" | "unsafe"

    # ─── Validation ───
    is_valid: bool
    validation_message: str
    matched_keywords: list[str]
    warnings: list[str]

    # ─── Genie Results ───
    genie_status: str
    genie_sql: str
    genie_description: str
    genie_data: list[dict]    # list of record dicts
    genie_columns: list[str]
    genie_row_count: int
    conversation_id: str

    # ─── Chart ───
    chart_json: Optional[str]          # Plotly figure JSON
    chart_type: str

    # ─── Summary ───
    narrative: str

    # ─── Error Handling ───
    error: Optional[str]
    current_node: str         # tracks which node is executing
