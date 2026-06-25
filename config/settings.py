"""
Central configuration for DB-Genie.
Reads from environment variables or .env file.
"""

import os
from dotenv import load_dotenv

load_dotenv()


# ─── Databricks Configuration ───
DATABRICKS_HOST = os.getenv("DATABRICKS_HOST", "")  # e.g. https://xxx.databricks.com
DATABRICKS_TOKEN = os.getenv("DATABRICKS_TOKEN", "")
GENIE_SPACE_ID = os.getenv("GENIE_SPACE_ID", "")
WAREHOUSE_ID = os.getenv("DATABRICKS_WAREHOUSE_ID", "")

# ─── LLM Configuration ───
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "databricks")  # "databricks", "openai", or "anthropic"
LLM_MODEL = os.getenv("LLM_MODEL", "databricks-meta-llama-3-1-70b-instruct")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ─── Genie API Settings ───
GENIE_POLL_INTERVAL_SECONDS = float(os.getenv("GENIE_POLL_INTERVAL", "3.0"))
GENIE_POLL_TIMEOUT_SECONDS = float(os.getenv("GENIE_POLL_TIMEOUT", "300.0"))

# ─── Unity Catalog ───
CATALOG = os.getenv("UC_CATALOG", "healthcare_insurance")
SCHEMA = os.getenv("UC_SCHEMA", "analytics")

# ─── App Settings ───
APP_TITLE = "DB-Genie: Healthcare Insurance Analytics"
CHART_THEME = "plotly_white"
MAX_CHART_ROWS = 500
