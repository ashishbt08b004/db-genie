---
name: analytics-pipeline
description: Pre-built LangGraph pipeline for NL analytics with intent routing, Genie execution, chart generation, and LLM summarization. Use this skill whenever you need to build a conversational analytics system, create a question-answering pipeline over structured data, or wire up Genie + LangGraph + charting + summarization. Triggers when users mention analytics pipelines, LangGraph for data questions, NL query orchestration, or building a chat-based analytics app.
---

# Analytics Pipeline Skill

A reusable, parameterized LangGraph StateGraph for natural language analytics. Plug in any Genie Space and LLM provider to get a full pipeline: validation, intent routing, SQL execution, chart generation, and narrative summarization.

## When to Use

- Building a conversational analytics application over any dataset
- Creating a Streamlit/Gradio chat interface for data questions
- Wiring up Genie + LangGraph + Plotly charting + LLM summaries
- Replicating the DB-Genie pattern on a new domain/dataset

## Quick Start

```python
from skills.genie_connector import GenieConnector
from skills.analytics_pipeline import AnalyticsPipeline, PipelineConfig

genie = GenieConnector(
    host="https://my-workspace.databricks.com",
    token="dapi_xxx",
    space_id="my-space-id",
)

config = PipelineConfig(
    genie=genie,
    llm_provider="anthropic",
    llm_model="claude-sonnet-4-20250514",
    api_key="sk-ant-xxx",
)

pipeline = AnalyticsPipeline(config)
result = pipeline.run("What are the top 10 customers by revenue?")

print(result["narrative"])     # Executive summary
print(result["genie_sql"])     # Generated SQL
print(result["chart_json"])    # Plotly chart JSON
print(result["genie_data"])    # Raw data rows
```

## Pipeline Graph

```
START → validate → classify_intent → genie_query → chart → summary → END
           |                              |
           +→ rejection → END      error_response → END
                                   summary_only → END
```

### Nodes

| Node | Purpose |
|------|---------|
| `validate` | Safety guardrails (PII, SQL injection) + domain relevance |
| `classify` | Routes to analytics vs. summary-only intent |
| `genie_query` | Sends question to Genie, polls, fetches results |
| `chart` | Auto-generates Plotly chart from result data |
| `summary` | LLM generates executive narrative from SQL + data |
| `rejection` | Handles invalid/unsafe questions with guidance |
| `error_response` | Handles Genie timeouts and API errors |
| `summary_only` | Handles cases where Genie returns description but no data rows |

## PipelineConfig

| Parameter | Default | Description |
|-----------|---------|-------------|
| `genie` | required | A `GenieConnector` instance |
| `llm_provider` | `"anthropic"` | `"anthropic"`, `"openai"`, or `"databricks"` |
| `llm_model` | `"claude-sonnet-4-20250514"` | Model name for summarization |
| `api_key` | `""` | API key for the LLM provider |
| `domain_keywords` | `[]` | Domain-specific terms for validation |
| `blocked_patterns` | PII/SQL defaults | Regex patterns to block unsafe questions |
| `out_of_scope_hints` | common defaults | Keywords that indicate off-topic questions |
| `summary_system_prompt` | analytics expert | System prompt for the summarization LLM |
| `chart_theme` | `"plotly_white"` | Plotly template for charts |
| `max_chart_rows` | `500` | Max rows to render in charts |

## PipelineState (Output)

The `run()` method returns a `PipelineState` dict with all fields populated:

| Field | Type | Description |
|-------|------|-------------|
| `user_question` | str | Original question |
| `intent` | str | Classified intent |
| `genie_sql` | str | Generated SQL |
| `genie_data` | list[dict] | Result rows |
| `genie_row_count` | int | Row count |
| `chart_json` | str | Plotly figure as JSON |
| `chart_type` | str | Inferred chart type |
| `narrative` | str | LLM executive summary |
| `error` | str | Error message (if any) |
| `conversation_id` | str | For follow-up questions |

## Customizing for a New Domain

1. **Change the Genie Space** — point `GenieConnector` to a different `space_id`
2. **Adjust guardrails** — set `domain_keywords` and `blocked_patterns` in config
3. **Customize summarization** — override `summary_system_prompt` for your domain
4. **Swap LLM provider** — change `llm_provider` and `llm_model`

The pipeline graph structure stays the same — only the config changes.
