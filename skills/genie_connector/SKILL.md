---
name: genie-connector
description: Abstracted Databricks Genie Space API client for sending NL questions and retrieving structured SQL + data results. Use this skill whenever you need to query data via Databricks Genie, build a Genie integration, or connect any application to a Genie Space. Triggers when users mention Genie API, Genie Space queries, NL-to-SQL via Databricks, or conversational analytics with Genie.
---

# Genie Connector Skill

A clean, domain-agnostic Python client for the Databricks Genie Space REST API. Handles the full conversation lifecycle — start, poll, and fetch results — with retry logic, multiple data extraction strategies, and structured output.

## When to Use

- Building any application that queries data through Databricks Genie
- Integrating Genie into a LangChain/LangGraph pipeline
- Testing Genie Space configurations programmatically
- Any scenario where you send NL questions and need SQL + tabular results back

## Quick Start

```python
from skills.genie_connector import GenieConnector

genie = GenieConnector(
    host="https://my-workspace.databricks.com",
    token="dapi_xxx",
    space_id="my-genie-space-id",
)

result = genie.ask("What are the top 10 customers by revenue?")
print(result.status)       # "COMPLETED"
print(result.sql)          # "SELECT customer_name, SUM(revenue)..."
print(result.data)         # pandas DataFrame
print(result.row_count)    # 10
print(result.text_summary) # Genie's natural language summary
```

## GenieResult

Every call to `ask()` returns a `GenieResult` dataclass:

| Field | Type | Description |
|-------|------|-------------|
| `status` | str | `COMPLETED`, `FAILED`, `TIMEOUT`, `ERROR` |
| `sql` | str | Generated SQL query |
| `description` | str | Genie's description of what the query does |
| `data` | DataFrame | Query result rows as a pandas DataFrame |
| `row_count` | int | Number of result rows |
| `columns` | list | Column names |
| `conversation_id` | str | For follow-up questions |
| `message_id` | str | Message identifier |
| `text_summary` | str | Genie's NL summary of results |
| `error` | str | Error message (if failed) |

### Serialization

```python
result.to_dict()     # JSON-serializable dict
result.to_markdown() # Formatted markdown for LLM consumption
```

## Follow-up Conversations

```python
r1 = genie.ask("Show total revenue by region")
r2 = genie.ask("Filter to just Q4", conversation_id=r1.conversation_id)
```

## Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| `host` | required | Databricks workspace URL |
| `token` | required | Personal access token (`dapi_...`) |
| `space_id` | required | Genie Space ID from the URL |
| `poll_interval` | 3.0 | Seconds between status polls |
| `poll_timeout` | 300.0 | Max seconds to wait (covers warehouse cold-start) |
| `http_timeout` | 60.0 | HTTP request timeout |

## Data Extraction Strategies

The connector automatically tries two strategies to fetch query results:

1. **Genie query-result endpoint** (primary) — uses `attachment_id` from the message response
2. **SQL Statement API** (fallback) — uses `statement_id` if the primary endpoint returns incomplete data

This dual-strategy approach handles differences across Databricks workspace versions and Genie API configurations.

## Error Handling

```python
result = genie.ask("...")
if result.status == "COMPLETED":
    process(result.data)
elif result.status == "TIMEOUT":
    print("Warehouse may be starting up — try again")
elif result.status == "ERROR":
    print(f"Failed: {result.error}")
```
