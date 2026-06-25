"""
Chart Generation Tool.
Takes query results and produces Plotly visualizations.
"""

import json
import base64
from io import BytesIO
from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

from langchain_core.tools import tool
from config.settings import CHART_THEME, MAX_CHART_ROWS

pio.templates.default = CHART_THEME

# ─── Chart type inference heuristics ───

def _infer_chart_type(df: pd.DataFrame, question: str) -> str:
    """Infer the best chart type from data shape and question keywords."""
    q = question.lower()
    ncols = len(df.columns)
    nrows = len(df)

    # Keyword-based hints
    if any(w in q for w in ["trend", "over time", "monthly", "quarterly", "yearly", "time series"]):
        return "line"
    if any(w in q for w in ["distribution", "histogram", "spread"]):
        return "histogram"
    if any(w in q for w in ["compare", "comparison", "vs", "versus"]):
        return "grouped_bar"
    if any(w in q for w in ["proportion", "share", "percentage", "breakdown", "composition"]):
        return "pie" if nrows <= 10 else "bar"
    if any(w in q for w in ["scatter", "correlation", "relationship"]):
        return "scatter"
    if any(w in q for w in ["top", "bottom", "highest", "lowest", "ranking"]):
        return "bar_horizontal"
    if any(w in q for w in ["heatmap", "matrix"]):
        return "heatmap"

    # Shape-based fallback
    has_date = any(df[c].dtype == "datetime64[ns]" for c in df.columns if c in df)
    if has_date:
        return "line"
    if nrows <= 8 and ncols <= 3:
        return "pie"
    if nrows <= 50:
        return "bar"
    return "bar"


def _looks_like_date_string(series: pd.Series) -> bool:
    """Check if a string series contains date-like values (not just numbers)."""
    sample = series.dropna().head(5).astype(str)
    import re
    date_pattern = re.compile(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\w{3,9}\s+\d{1,2}')
    matches = sum(1 for v in sample if date_pattern.search(str(v)))
    return matches >= len(sample) * 0.5


def _coerce_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert string columns to numeric or datetime where possible.
    Genie returns all data_array values as strings.
    IMPORTANT: Try numeric FIRST to avoid treating numbers as epoch timestamps."""
    df = df.copy()
    for col in df.columns:
        if df[col].dtype != "object":
            continue

        # Try numeric first — this is critical to avoid misinterpreting
        # dollar amounts like 78921089.51 as epoch timestamps
        try:
            converted = pd.to_numeric(df[col], errors="coerce")
            non_null = converted.notna().sum()
            if non_null > len(df) * 0.5:
                df[col] = converted
                continue
        except (ValueError, TypeError):
            pass

        # Only try datetime if the string values actually look like dates
        if _looks_like_date_string(df[col]):
            try:
                converted = pd.to_datetime(df[col], errors="coerce")
                if converted.notna().sum() > len(df) * 0.5:
                    df[col] = converted
            except (ValueError, TypeError):
                pass
    return df


def _detect_columns(df: pd.DataFrame) -> dict:
    """Detect which columns are categorical, numeric, and date-like.
    Assumes _coerce_types has already been applied."""
    cats, nums, dates = [], [], []
    for col in df.columns:
        dtype = df[col].dtype

        # Already a datetime type (from _coerce_types)
        if pd.api.types.is_datetime64_any_dtype(dtype):
            dates.append(col)
        elif dtype in ("float64", "int64", "float32", "int32"):
            nums.append(col)
        elif dtype == "object":
            cats.append(col)
        else:
            cats.append(col)
    return {"categorical": cats, "numeric": nums, "dates": dates}


def _create_chart(
    df: pd.DataFrame, chart_type: str, question: str
) -> Optional[go.Figure]:
    """Create a Plotly figure based on chart type and data."""
    # Coerce all string columns to proper types first
    df = _coerce_types(df)

    cols = _detect_columns(df)
    cats = cols["categorical"]
    nums = cols["numeric"]
    dates = cols["dates"]

    # Truncate for rendering performance
    df = df.head(MAX_CHART_ROWS)

    # Convert detected date columns
    for d in dates:
        df[d] = pd.to_datetime(df[d], errors="coerce")

    x_col = dates[0] if dates else (cats[0] if cats else df.columns[0])
    y_col = nums[0] if nums else df.columns[1] if len(df.columns) > 1 else df.columns[0]

    # Color/group column: use the first categorical column that ISN'T the x_col
    color_col = None
    for c in cats:
        if c != x_col:
            color_col = c
            break

    title = question[:80] + ("..." if len(question) > 80 else "")

    try:
        if chart_type == "line":
            fig = px.line(df, x=x_col, y=y_col, color=color_col, title=title, markers=True)
        elif chart_type == "bar":
            fig = px.bar(df, x=x_col, y=y_col, color=color_col, title=title)
        elif chart_type == "bar_horizontal":
            fig = px.bar(df, x=y_col, y=x_col, color=color_col, title=title, orientation="h")
        elif chart_type == "grouped_bar":
            fig = px.bar(df, x=x_col, y=y_col, color=color_col, barmode="group", title=title)
        elif chart_type == "pie":
            fig = px.pie(df, names=x_col, values=y_col, title=title)
        elif chart_type == "scatter":
            y2 = nums[1] if len(nums) > 1 else y_col
            fig = px.scatter(df, x=y_col, y=y2, color=cats[0] if cats else None,
                             title=title, size_max=10)
        elif chart_type == "histogram":
            fig = px.histogram(df, x=y_col, title=title)
        elif chart_type == "heatmap":
            fig = px.density_heatmap(df, x=x_col, y=cats[1] if len(cats) > 1 else y_col,
                                     z=y_col, title=title)
        else:
            fig = px.bar(df, x=x_col, y=y_col, title=title)

        fig.update_layout(
            height=500,
            margin=dict(l=60, r=30, t=60, b=60),
            font=dict(size=12),
        )
        return fig

    except Exception:
        return None


def figure_to_json(fig: go.Figure) -> str:
    """Serialize a Plotly figure to JSON for Streamlit rendering."""
    return pio.to_json(fig)


def figure_to_base64_png(fig: go.Figure, width: int = 900, height: int = 500) -> str:
    """Render a Plotly figure to base64-encoded PNG."""
    img_bytes = pio.to_image(fig, format="png", width=width, height=height)
    return base64.b64encode(img_bytes).decode("utf-8")


@tool(parse_docstring=True)
def generate_chart(
    data_json: str,
    question: str,
    chart_type: str = "",
) -> str:
    """Generate a Plotly chart from query result data.

    Takes tabular data (as JSON array of records) and a natural language question,
    automatically infers the best chart type, and returns a Plotly figure as JSON.

    Args:
        data_json: JSON string of data records (list of dicts from query results).
        question: The original natural language question (used to infer chart type).
        chart_type: Optional override for chart type (line, bar, pie, scatter, etc.).
    """
    try:
        records = json.loads(data_json)
        if not records:
            return json.dumps({"error": "No data to chart", "chart_json": None})

        df = pd.DataFrame(records)

        # Auto-convert numeric-looking string columns
        for col in df.columns:
            if df[col].dtype == "object":
                try:
                    df[col] = pd.to_numeric(df[col])
                except (ValueError, TypeError):
                    pass

        if not chart_type:
            chart_type = _infer_chart_type(df, question)

        fig = _create_chart(df, chart_type, question)

        if fig is None:
            return json.dumps({"error": "Could not create chart", "chart_json": None})

        return json.dumps({
            "chart_type": chart_type,
            "chart_json": figure_to_json(fig),
            "row_count": len(df),
            "columns": list(df.columns),
            "error": None,
        })

    except Exception as e:
        return json.dumps({"error": str(e), "chart_json": None})
