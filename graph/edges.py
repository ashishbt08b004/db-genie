"""
Conditional edge routing logic for the analytics pipeline.
"""

from typing import Literal
from graph.state import AnalyticsState


def route_after_validation(
    state: AnalyticsState,
) -> Literal["classify_intent", "rejection"]:
    """Route based on validation result: valid questions proceed, invalid are rejected."""
    if state.get("is_valid", False):
        return "classify_intent"
    return "rejection"


def route_after_intent(
    state: AnalyticsState,
) -> Literal["genie_query", "summary", "rejection"]:
    """Route based on classified intent."""
    intent = state.get("intent", "")
    if intent == "analytics":
        return "genie_query"
    if intent == "summary_only":
        # Summary-only still needs data, so go through Genie first
        return "genie_query"
    return "rejection"


def route_after_genie(
    state: AnalyticsState,
) -> Literal["chart_and_summary", "summary_only", "error_response"]:
    """Route based on Genie query outcome."""
    if state.get("error"):
        return "error_response"
    if not state.get("genie_data"):
        return "summary_only"
    return "chart_and_summary"
