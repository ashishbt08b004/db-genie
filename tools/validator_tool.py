"""
Schema Validator & Guardrails Tool.
Validates that user questions map to known schema entities and enforces safety rules.
"""

import json
import re
from langchain_core.tools import tool

# ─── Known schema entities ───
KNOWN_TABLES = {
    "members", "providers", "facilities", "plan_offerings",
    "icd10_reference", "cpt_reference", "ndc_reference",
    "enrollments", "medical_claims", "claim_lines",
    "pharmacy_claims", "prior_authorizations", "appeals",
    "premium_payments", "member_risk_scores", "provider_network",
    "grievances",
}

DOMAIN_KEYWORDS = {
    # Claims domain
    "claim", "claims", "billed", "paid", "allowed", "denied", "denial",
    "adjudication", "submission", "copay", "coinsurance", "deductible",
    "readmission", "drg", "place of service",
    # Member domain
    "member", "patient", "enrollee", "enrollment", "eligibility",
    "demographics", "age", "gender", "state", "plan",
    # Provider domain
    "provider", "physician", "doctor", "specialist", "npi",
    "network", "in-network", "out-of-network", "facility", "hospital",
    # Pharmacy domain
    "pharmacy", "prescription", "drug", "medication", "ndc",
    "generic", "brand", "specialty drug", "fill", "refill",
    # Authorization domain
    "authorization", "prior auth", "pre-auth", "approval",
    "utilization", "review",
    # Financial domain
    "premium", "payment", "cost", "spend", "revenue", "loss ratio",
    "collection", "subsidy",
    # Risk/Quality domain
    "risk score", "hcc", "chronic", "care management",
    "grievance", "complaint", "appeal", "satisfaction",
    # Analytics keywords
    "average", "total", "count", "trend", "top", "bottom",
    "rate", "percentage", "distribution", "comparison",
    "monthly", "quarterly", "yearly", "by state", "by plan",
}

# ─── Safety guardrails ───
PII_PATTERNS = [
    r"\bssn\b", r"\bsocial\s*security\b", r"\btax\s*id\b",
    r"\bcredit\s*card\b", r"\bbank\s*account\b",
    r"\bpassword\b", r"\bshow\s+me\s+all\s+member\s+names\b",
    r"\blist\s+all\s+emails\b", r"\bphone\s+numbers?\s+for\s+all\b",
    r"\bfull\s+address\b",
]

HARMFUL_PATTERNS = [
    r"\bdrop\s+table\b", r"\bdelete\s+from\b", r"\btruncate\b",
    r"\binsert\s+into\b", r"\bupdate\s+.*\s+set\b", r"\balter\s+table\b",
    r"\bcreate\s+table\b", r"\bgrant\b", r"\brevoke\b",
]

OUT_OF_SCOPE_HINTS = [
    "weather", "stock price", "sports", "recipe", "movie",
    "who is the president", "tell me a joke", "write a poem",
]


def _check_domain_relevance(question: str) -> tuple[bool, str]:
    """Check if the question is relevant to healthcare insurance analytics."""
    q = question.lower()

    # Check for out-of-scope topics
    for hint in OUT_OF_SCOPE_HINTS:
        if hint in q:
            return False, f"This question appears to be about '{hint}', which is outside the healthcare insurance analytics domain."

    # Check for domain keyword matches
    matches = [kw for kw in DOMAIN_KEYWORDS if kw in q]
    if not matches:
        # Lenient: allow if it looks like a data question
        data_signals = ["how many", "what is", "show me", "list", "top", "average",
                        "total", "compare", "which", "where", "when", "trend"]
        has_signal = any(s in q for s in data_signals)
        if not has_signal:
            return False, "Could not identify healthcare insurance analytics intent. Try rephrasing with specific terms like 'claims', 'members', 'pharmacy', 'providers', etc."
    return True, ""


def _check_safety(question: str) -> tuple[bool, str]:
    """Check for PII exposure or harmful SQL injection attempts."""
    q = question.lower()

    for pattern in PII_PATTERNS:
        if re.search(pattern, q):
            return False, "This question may expose Protected Health Information (PHI) or Personally Identifiable Information (PII). Please rephrase to ask for aggregated or de-identified data."

    for pattern in HARMFUL_PATTERNS:
        if re.search(pattern, q):
            return False, "This question contains SQL modification keywords that are not permitted. Only read-only analytical queries are supported."

    return True, ""


@tool(parse_docstring=True)
def validate_question(question: str) -> str:
    """Validate a user question against schema coverage and safety guardrails.

    Checks that the question is relevant to the healthcare insurance analytics domain,
    doesn't attempt to expose PII/PHI, and doesn't contain harmful SQL patterns.
    Returns validation status with reasons.

    Args:
        question: The user's natural language question to validate.
    """
    results = {
        "is_valid": True,
        "question": question,
        "domain_relevant": True,
        "safety_passed": True,
        "matched_keywords": [],
        "warnings": [],
        "rejection_reason": None,
    }

    # Safety check (hard block)
    safe, safety_msg = _check_safety(question)
    if not safe:
        results["is_valid"] = False
        results["safety_passed"] = False
        results["rejection_reason"] = safety_msg
        return json.dumps(results)

    # Domain relevance check (soft warning or block)
    relevant, relevance_msg = _check_domain_relevance(question)
    if not relevant:
        results["is_valid"] = False
        results["domain_relevant"] = False
        results["rejection_reason"] = relevance_msg
        return json.dumps(results)

    # Keyword matching for transparency
    q = question.lower()
    results["matched_keywords"] = [kw for kw in DOMAIN_KEYWORDS if kw in q]

    # Warnings for potentially expensive queries
    if any(w in q for w in ["all members", "all claims", "all providers", "everything"]):
        results["warnings"].append("This query may return a large result set. Consider adding filters.")

    return json.dumps(results)
