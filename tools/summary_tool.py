"""
LLM Summarizer Tool.
Generates executive-style narrative summaries from query results.
"""

import json
from typing import Optional

from langchain_core.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage, HumanMessage

from config.settings import LLM_PROVIDER, LLM_MODEL, DATABRICKS_HOST, DATABRICKS_TOKEN, OPENAI_API_KEY, ANTHROPIC_API_KEY

# ─── LLM Factory ───

_llm_instance: Optional[BaseChatModel] = None


def get_llm() -> BaseChatModel:
    """Get or create the LLM instance based on configuration."""
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    if LLM_PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic
        _llm_instance = ChatAnthropic(
            model=LLM_MODEL or "claude-sonnet-4-6",
            api_key=ANTHROPIC_API_KEY,
            temperature=0.3,
            max_tokens=1024,
        )
    elif LLM_PROVIDER == "openai":
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(
            model=LLM_MODEL or "gpt-4o",
            api_key=OPENAI_API_KEY,
            temperature=0.3,
        )
    else:
        # Databricks Foundation Model or serving endpoint
        from langchain_community.chat_models import ChatDatabricks
        _llm_instance = ChatDatabricks(
            endpoint=LLM_MODEL,
            temperature=0.3,
        )
    return _llm_instance


SUMMARY_SYSTEM_PROMPT = """You are a healthcare insurance analytics expert. Given query results
from a healthcare insurance database, provide a concise executive summary.

Guidelines:
- Lead with the key insight or finding
- Include specific numbers and percentages
- Note any trends, outliers, or areas of concern
- Use healthcare insurance terminology appropriately
- Keep the summary to 3-5 sentences
- If the data suggests actionable recommendations, mention them briefly
- Format currency values with $ and commas
- Format percentages to 1 decimal place"""


@tool(parse_docstring=True)
def summarize_results(
    question: str,
    sql: str,
    data_json: str,
    row_count: int,
) -> str:
    """Generate an executive narrative summary of healthcare analytics query results.

    Takes the original question, generated SQL, and result data, then produces
    a concise business-friendly summary with key insights and trends.

    Args:
        question: The original natural language question that was asked.
        sql: The SQL query that was generated and executed.
        data_json: JSON string of query result data (list of dicts).
        row_count: Total number of result rows.
    """
    try:
        records = json.loads(data_json) if isinstance(data_json, str) else data_json
        # Truncate data for LLM context
        preview = records[:50] if len(records) > 50 else records
        data_preview = json.dumps(preview, indent=2, default=str)

        user_msg = f"""Question: {question}

SQL Query:
```sql
{sql}
```

Total rows returned: {row_count}

Data (first {len(preview)} rows):
{data_preview}

Provide a concise executive summary of these results."""

        llm = get_llm()
        response = llm.invoke([
            SystemMessage(content=SUMMARY_SYSTEM_PROMPT),
            HumanMessage(content=user_msg),
        ])

        return json.dumps({
            "summary": response.content,
            "error": None,
        })

    except Exception as e:
        return json.dumps({
            "summary": None,
            "error": f"Summarization failed: {str(e)}",
        })
