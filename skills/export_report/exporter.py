"""
Export / Report Skill.
Generates PDF reports, HTML summaries, or Slack-formatted messages from analytics sessions.

Usage:
    from skills.export_report import ReportExporter, ConversationEntry

    entries = [
        ConversationEntry(
            question="What are the top 10 drugs by spend?",
            sql="SELECT ...",
            narrative="The top drugs are...",
            chart_json="{...}",
            data=[{"drug": "X", "spend": 1000}],
        ),
    ]
    exporter = ReportExporter(title="Weekly Analytics Report")
    exporter.to_html(entries, "report.html")
    exporter.to_slack(entries)
"""

import json
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class ConversationEntry:
    """A single question-answer pair from an analytics session."""
    question: str
    sql: str = ""
    narrative: str = ""
    chart_json: str = ""
    data: list[dict] = field(default_factory=list)
    row_count: int = 0
    chart_type: str = ""
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
        if not self.row_count and self.data:
            self.row_count = len(self.data)


class ReportExporter:
    """
    Generates formatted reports from analytics conversation sessions.
    Supports HTML, Slack markdown, and plain text.
    """

    def __init__(
        self,
        title: str = "Analytics Report",
        subtitle: str = "",
        author: str = "DB-Genie",
        logo_url: str = "",
    ):
        self.title = title
        self.subtitle = subtitle or f"Generated on {datetime.now().strftime('%B %d, %Y')}"
        self.author = author
        self.logo_url = logo_url

    # ─── HTML Report ───

    def to_html(self, entries: list[ConversationEntry], output_path: str) -> str:
        """Generate a standalone HTML report with embedded charts."""
        sections = []
        for i, entry in enumerate(entries):
            chart_html = ""
            if entry.chart_json:
                chart_html = f"""
                <div id="chart-{i}" class="chart-container"></div>
                <script>
                    var chartData_{i} = {entry.chart_json};
                    Plotly.newPlot('chart-{i}', chartData_{i}.data, chartData_{i}.layout,
                        {{responsive: true, displayModeBar: false}});
                </script>"""

            data_html = ""
            if entry.data:
                preview = entry.data[:20]
                if preview:
                    headers = list(preview[0].keys())
                    rows_html = "".join(
                        "<tr>" + "".join(f"<td>{row.get(h, '')}</td>" for h in headers) + "</tr>"
                        for row in preview
                    )
                    data_html = f"""
                    <details>
                        <summary>Data Preview ({entry.row_count} rows)</summary>
                        <table class="data-table">
                            <thead><tr>{"".join(f"<th>{h}</th>" for h in headers)}</tr></thead>
                            <tbody>{rows_html}</tbody>
                        </table>
                    </details>"""

            sql_html = ""
            if entry.sql:
                sql_html = f"""
                <details>
                    <summary>Generated SQL</summary>
                    <pre><code class="sql">{entry.sql}</code></pre>
                </details>"""

            sections.append(f"""
            <div class="section">
                <h2>Q{i+1}: {entry.question}</h2>
                <div class="narrative">{entry.narrative}</div>
                {chart_html}
                {sql_html}
                {data_html}
            </div>""")

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{self.title}</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
               max-width: 900px; margin: 0 auto; padding: 40px 20px;
               color: #1a1a2e; background: #fafafa; }}
        .header {{ text-align: center; margin-bottom: 40px; padding-bottom: 20px;
                   border-bottom: 3px solid #1971c2; }}
        .header h1 {{ font-size: 2em; color: #1971c2; }}
        .header .subtitle {{ color: #666; margin-top: 8px; }}
        .section {{ background: white; border-radius: 8px; padding: 24px;
                    margin-bottom: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        .section h2 {{ color: #1971c2; margin-bottom: 12px; font-size: 1.2em; }}
        .narrative {{ line-height: 1.6; margin-bottom: 16px; }}
        .chart-container {{ margin: 16px 0; }}
        details {{ margin: 12px 0; }}
        summary {{ cursor: pointer; color: #1971c2; font-weight: 500; }}
        pre {{ background: #f4f4f8; padding: 12px; border-radius: 4px;
               overflow-x: auto; font-size: 0.85em; margin-top: 8px; }}
        .data-table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 0.85em; }}
        .data-table th, .data-table td {{ padding: 6px 10px; border: 1px solid #e0e0e0; text-align: left; }}
        .data-table th {{ background: #f0f4ff; }}
        .footer {{ text-align: center; color: #999; margin-top: 40px; font-size: 0.85em; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{self.title}</h1>
        <div class="subtitle">{self.subtitle}</div>
    </div>
    {"".join(sections)}
    <div class="footer">
        Generated by {self.author} | {datetime.now().strftime('%Y-%m-%d %H:%M')}
    </div>
</body>
</html>"""

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"HTML report saved to {output_path}")
        return output_path

    # ─── Slack Format ───

    def to_slack(self, entries: list[ConversationEntry]) -> str:
        """Generate Slack-compatible mrkdwn summary."""
        blocks = [f"*{self.title}*\n_{self.subtitle}_\n"]

        for i, entry in enumerate(entries):
            block = f"\n*Q{i+1}: {entry.question}*\n"
            if entry.narrative:
                block += f"{entry.narrative}\n"
            if entry.sql:
                block += f"\n```{entry.sql}```\n"
            if entry.row_count:
                block += f"_({entry.row_count} rows returned)_\n"
            blocks.append(block)

        blocks.append(f"\n_Generated by {self.author}_")
        return "\n---\n".join(blocks)

    # ─── Plain Text ───

    def to_text(self, entries: list[ConversationEntry]) -> str:
        """Generate plain text report."""
        lines = [
            f"{'=' * 60}",
            f"  {self.title}",
            f"  {self.subtitle}",
            f"{'=' * 60}",
            "",
        ]

        for i, entry in enumerate(entries):
            lines.append(f"--- Q{i+1}: {entry.question} ---")
            if entry.narrative:
                lines.append(f"\n{entry.narrative}\n")
            if entry.sql:
                lines.append(f"SQL:\n{entry.sql}\n")
            if entry.row_count:
                lines.append(f"({entry.row_count} rows returned)\n")

        lines.append(f"\nGenerated by {self.author} | {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        return "\n".join(lines)

    # ─── From Pipeline State ───

    @staticmethod
    def from_pipeline_states(states: list[dict]) -> list[ConversationEntry]:
        """Convert a list of pipeline result states to ConversationEntries."""
        entries = []
        for state in states:
            entries.append(ConversationEntry(
                question=state.get("user_question", ""),
                sql=state.get("genie_sql", ""),
                narrative=state.get("narrative", ""),
                chart_json=state.get("chart_json", ""),
                data=state.get("genie_data", []),
                row_count=state.get("genie_row_count", 0),
                chart_type=state.get("chart_type", ""),
            ))
        return entries
