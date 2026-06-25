---
name: export-report
description: Generate HTML reports, Slack summaries, and plain text exports from analytics conversation sessions. Use this skill whenever you need to export analytics results as a report, share query results on Slack, create a PDF-ready HTML document from data insights, or format pipeline output for stakeholders. Triggers when users mention exporting results, generating reports, sharing analytics, Slack summaries, or creating dashboards from conversation history.
---

# Export / Report Skill

Converts analytics session conversations into formatted reports. Takes a list of question-answer pairs (with SQL, charts, and narratives) and produces standalone HTML reports, Slack-formatted messages, or plain text summaries.

## When to Use

- Exporting a series of analytics queries as a shareable report
- Posting analytics summaries to Slack channels
- Creating HTML reports with embedded interactive Plotly charts
- Formatting pipeline output for executive stakeholders

## Quick Start

```python
from skills.export_report import ReportExporter, ConversationEntry

entries = [
    ConversationEntry(
        question="What are the top 10 drugs by plan spend?",
        sql="SELECT drug_name, SUM(plan_paid) ...",
        narrative="Keytruda leads at $78.9M, followed by Humira at $48.7M...",
        chart_json='{"data": [...], "layout": {...}}',
        data=[{"drug_name": "Keytruda", "total_plan_spend": 78921089}],
    ),
    ConversationEntry(
        question="What is the denial rate by reason?",
        narrative="Pre-auth not obtained is the top denial reason at 22.3%...",
    ),
]

exporter = ReportExporter(title="Weekly Healthcare Analytics")
```

## Output Formats

### HTML Report (with interactive charts)

```python
exporter.to_html(entries, "report.html")
```

Produces a standalone HTML file with:
- Styled header with title and date
- Each question as a section with narrative, embedded Plotly chart, collapsible SQL, and data preview table
- Responsive layout, works in any browser
- No external dependencies (Plotly loaded from CDN)

### Slack Message

```python
slack_text = exporter.to_slack(entries)
# Post to Slack via webhook or API
```

Produces Slack-compatible `mrkdwn` with bold questions, narratives, and code-formatted SQL.

### Plain Text

```python
text = exporter.to_text(entries)
# Email, file, or print
```

## From Pipeline States

If you're using the `AnalyticsPipeline` skill, convert pipeline results directly:

```python
from skills.analytics_pipeline import AnalyticsPipeline
from skills.export_report import ReportExporter

pipeline = AnalyticsPipeline(config)
states = [
    pipeline.run("Top drugs by spend?"),
    pipeline.run("Denial rate by reason?"),
    pipeline.run("Monthly claims trend?"),
]

entries = ReportExporter.from_pipeline_states(states)
exporter = ReportExporter(title="Monthly Analytics Report")
exporter.to_html(entries, "monthly_report.html")
exporter.to_slack(entries)
```

## ConversationEntry Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `question` | str | yes | The NL question asked |
| `sql` | str | no | Generated SQL query |
| `narrative` | str | no | LLM-generated summary |
| `chart_json` | str | no | Plotly figure JSON (embedded in HTML) |
| `data` | list[dict] | no | Raw result rows (shown as preview table) |
| `row_count` | int | auto | Number of rows (auto-computed from data) |
| `chart_type` | str | no | Chart type for metadata |
| `timestamp` | str | auto | ISO timestamp (auto-generated) |

## ReportExporter Options

| Parameter | Default | Description |
|-----------|---------|-------------|
| `title` | `"Analytics Report"` | Report header title |
| `subtitle` | auto-generated date | Subtitle text |
| `author` | `"DB-Genie"` | Attribution footer |
| `logo_url` | `""` | Optional logo URL for HTML header |
