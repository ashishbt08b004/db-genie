# DB-Genie: NLP-Based Healthcare Insurance Analytics

A prototype for conversational analytics on healthcare insurance data, powered by **Databricks Genie**, **LangChain**, and **LangGraph**.

Users ask natural language questions about claims, members, pharmacy, authorizations, premiums, and more — the system translates them to SQL via Databricks Genie, executes against Unity Catalog tables, and returns charts + narrative summaries.

---

## Architecture

```
User (Streamlit Chat)
        │
        ▼
┌─────────────────────────────────────────────┐
│           LangGraph Orchestration            │
│                                              │
│  validate ─► classify_intent ─► genie_query  │
│      │                              │        │
│      ▼                              ▼        │
│  rejection                   chart + summary │
│      │                              │        │
│      ▼                              ▼        │
│     END                            END       │
└─────────────────────────────────────────────┘
        │                    │
        ▼                    ▼
┌──────────────┐   ┌─────────────────┐
│  LangChain   │   │   Databricks    │
│  Tools (4)   │   │   Genie Space   │
│              │   │   + Unity       │
│  - Genie API │   │     Catalog     │
│  - Chart Gen │   │                 │
│  - Summarize │   │  17 Healthcare  │
│  - Validator │   │  Insurance      │
│              │   │  Tables         │
└──────────────┘   └─────────────────┘
```

[Open interactive architecture diagram in Mermaid Editor](https://l.mermaid.ai/KOUeB2)

---

## What Has Been Built

### Phase 1 — Data Foundation (Complete)

Generated a comprehensive synthetic healthcare insurance dataset: **17 interrelated tables, ~3M+ rows, ~512 MB**.

**Reference Tables (fixed size):**

| Table | Rows | Description |
|-------|------|-------------|
| `icd10_reference` | 55 | ICD-10 diagnosis codes with chronic/HCC flags |
| `cpt_reference` | 49 | CPT procedure codes with RVUs and avg costs |
| `ndc_reference` | 34 | National Drug Codes with manufacturer, class, cost |
| `plan_offerings` | 15 | HMO/PPO/EPO/HDHP/MA/Medicaid plans with full benefit structure |

**Dimension Tables:**

| Table | Rows | Description |
|-------|------|-------------|
| `members` | 50,000 | Demographics, race/ethnicity, language, employment, population-weighted US states |
| `providers` | 8,000 | 26 specialties, credentials (MD/DO/NP/PA), telehealth flags, board certification |
| `facilities` | 2,000 | 15 facility types, bed counts, trauma levels, ICU availability |

**Fact Tables:**

| Table | Rows | Description |
|-------|------|-------------|
| `medical_claims` | 500,000 | Billed/allowed/paid amounts, deductible/copay/coinsurance splits, denial reasons, readmission flags, DRG codes |
| `claim_lines` | 1,500,887 | CPT codes, modifiers, units, line-level payments |
| `pharmacy_claims` | 300,000 | NDC codes, generic/brand/specialty, mail-order, DAW codes |
| `enrollments` | 75,019 | Multi-period enrollment, subscriber relationships, employer groups |
| `prior_authorizations` | 120,000 | 15 service types, urgency levels, turnaround times, appeal flags |
| `appeals` | 25,000 | 3 appeal levels, overturn rates, external review |
| `premium_payments` | 584,003 | Monthly billing, subsidies, grace periods, late fees |
| `member_risk_scores` | 324,284 | HCC scores, predicted costs, care management enrollment |
| `provider_network` | 23,908 | Tier assignments, fee schedule %, contract dates |
| `grievances` | 15,000 | 10 categories, satisfaction scores, escalation tracking |

Data is generated using the `Faker` library with domain-specific rules for ICD-10, CPT, and NDC codes, realistic cost distributions, and population-weighted state assignments.

### Phase 2 — Databricks SQL (Complete)

Six SQL scripts ready to execute in order on any Databricks workspace:

| Script | Purpose |
|--------|---------|
| `sql/01_create_catalog_schema.sql` | Creates `healthcare_insurance` catalog and `analytics` schema in Unity Catalog |
| `sql/02_create_reference_tables.sql` | DDL for 4 reference/lookup tables with detailed column comments |
| `sql/03_create_dimension_tables.sql` | DDL for members, providers, facilities |
| `sql/04_create_fact_tables.sql` | DDL for all 10 fact tables |
| `sql/05_load_data.sql` | `COPY INTO` statements to load CSVs from a Databricks Volume + row count verification |
| `sql/06_sample_analytics_queries.sql` | 20+ analytics queries across 7 domains (claims, members, pharmacy, auth/appeals, financial, provider, grievances) |

Every column in every table has a descriptive `COMMENT` — this is critical for Databricks Genie accuracy.

### Phase 3 — LangChain Tool Layer (Complete)

Four tools built as LangChain `@tool` functions:

| Tool | File | Description |
|------|------|-------------|
| `databricks_genie_query` | `tools/genie_tool.py` | Full Genie Space API client: start conversation, poll for results, fetch query data. Includes `GenieClient` class and `GenieResult` dataclass. |
| `generate_chart` | `tools/chart_tool.py` | Auto-infers chart type (line, bar, pie, scatter, histogram, heatmap, horizontal bar) from data shape and question keywords. Outputs Plotly JSON. |
| `summarize_results` | `tools/summary_tool.py` | LLM-powered executive summaries. Supports Databricks Foundation Models or OpenAI as backend. |
| `validate_question` | `tools/validator_tool.py` | Safety guardrails (PII/PHI blocking, SQL injection detection) and domain relevance validation against healthcare insurance terminology. |

### Phase 4 — LangGraph Orchestration (Complete)

A compiled `StateGraph` pipeline with:

- **8 nodes**: `validate`, `classify_intent`, `genie_query`, `chart`, `summary`, `rejection`, `error_response`, `summary_only`
- **3 conditional routing edges**: post-validation (valid vs. rejected), post-intent (analytics vs. summary vs. out-of-scope), post-genie (data vs. no-data vs. error)
- **State schema** (`AnalyticsState`): tracks user question, intent, validation results, Genie SQL/data/columns, chart JSON, narrative, errors, and conversation ID for follow-ups

### Phase 5 — Streamlit UI (Complete)

A chat-style web interface (`app/streamlit_app.py`) with:

- Conversational chat input with message history
- 10 pre-loaded sample questions in the sidebar
- Inline Plotly chart rendering
- SQL transparency panel (expandable)
- Data preview table (expandable, first 100 rows)
- Query metadata panel (intent, status, keywords, warnings)
- Follow-up conversation support via Genie conversation IDs
- Connection status display

---

## Project Structure

```
db-genie/
├── .env.example                    # Template for environment variables
├── requirements.txt                # Python dependencies
├── PLAN.md                         # Full project plan and architecture details
├── README.md                       # This file
│
├── config/
│   ├── __init__.py
│   ├── settings.py                 # Central configuration (reads from .env)
│   └── schemas/
│       └── healthcare_insurance.yaml  # Table schema definitions
│
├── data_generation/
│   ├── generate_all.py             # Main data generator (17 tables)
│   ├── reference_data.py           # ICD-10, CPT, NDC, plan, specialty constants
│   ├── generators/
│   │   └── __init__.py
│   └── output/                     # Generated CSV files (~512 MB)
│       ├── members.csv
│       ├── medical_claims.csv
│       ├── claim_lines.csv
│       ├── pharmacy_claims.csv
│       ├── ... (17 CSV files total)
│
├── sql/
│   ├── 01_create_catalog_schema.sql
│   ├── 02_create_reference_tables.sql
│   ├── 03_create_dimension_tables.sql
│   ├── 04_create_fact_tables.sql
│   ├── 05_load_data.sql
│   └── 06_sample_analytics_queries.sql
│
├── tools/
│   ├── __init__.py
│   ├── genie_tool.py               # Databricks Genie Space API client
│   ├── chart_tool.py               # Plotly chart generation with auto-inference
│   ├── summary_tool.py             # LLM-powered narrative summaries
│   └── validator_tool.py           # Safety guardrails + domain validation
│
├── graph/
│   ├── __init__.py
│   ├── state.py                    # AnalyticsState TypedDict definition
│   ├── nodes.py                    # All graph node functions
│   ├── edges.py                    # Conditional routing logic
│   └── pipeline.py                 # Compiled LangGraph StateGraph + runner
│
└── app/
    └── streamlit_app.py            # Streamlit chat UI
```

---

## Steps to Launch

### Prerequisites

- Python 3.9+
- A Databricks workspace with Unity Catalog enabled
- A Databricks SQL Warehouse (Serverless or Pro)
- A Databricks Genie Space configured for the `healthcare_insurance.analytics` schema

### 1. Install Dependencies

```bash
cd db-genie
pip install -r requirements.txt
```

### 2. Generate Dummy Data

The full dataset (~512 MB) is already generated in `data_generation/output/`. To regenerate or adjust scale:

```bash
# Full dataset (default)
cd data_generation
python generate_all.py

# 10% scale for quick testing
python generate_all.py --scale 0.1

# Custom output directory
python generate_all.py --output-dir /path/to/output
```

### 3. Load Data into Databricks

**Step 3a: Create tables in Databricks**

Open a Databricks SQL editor or notebook and run the SQL scripts in order:

```
sql/01_create_catalog_schema.sql
sql/02_create_reference_tables.sql
sql/03_create_dimension_tables.sql
sql/04_create_fact_tables.sql
```

**Step 3b: Upload CSV files**

Upload all CSV files from `data_generation/output/` to a Databricks Volume:

```
/Volumes/healthcare_insurance/analytics/raw_data/
```

You can do this via the Databricks UI (Catalog > Volumes > Upload) or the Databricks CLI:

```bash
databricks fs cp data_generation/output/ dbfs:/Volumes/healthcare_insurance/analytics/raw_data/ --recursive
```

**Step 3c: Load data into tables**

Run `sql/05_load_data.sql` in the Databricks SQL editor. This uses `COPY INTO` to load each CSV into its corresponding Delta table. The script ends with a row count verification query.

### 4. Configure Databricks Genie Space

1. Go to your Databricks workspace > **Genie** (left sidebar)
2. Create a new Genie Space
3. Connect it to the `healthcare_insurance.analytics` schema
4. Add sample questions from `sql/06_sample_analytics_queries.sql` (the natural language versions in the SQL comments)
5. Add domain instructions:
   - "Denial rate = denied claims / total claims"
   - "Medical loss ratio = total claims paid / total premiums collected"
   - "Readmission = inpatient admission within 30 days of prior discharge"
   - "HCC risk score of 1.0 = average risk; higher = more expensive"
6. Copy the **Space ID** from the Genie Space URL

### 5. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your Databricks credentials:

```
DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
DATABRICKS_TOKEN=dapi_xxxxxxxxxxxxxxxx
GENIE_SPACE_ID=your-genie-space-id-from-step-4
DATABRICKS_WAREHOUSE_ID=your-sql-warehouse-id

# LLM for summaries (pick one)
LLM_PROVIDER=databricks
LLM_MODEL=databricks-meta-llama-3-1-70b-instruct
# OR
# LLM_PROVIDER=openai
# LLM_MODEL=gpt-4o
# OPENAI_API_KEY=sk-xxxxxxx
```

### 6. Launch the App

```bash
streamlit run app/streamlit_app.py
```

The app opens at `http://localhost:8501`. Try a sample question from the sidebar or type your own.

### 7. Verify End-to-End

Try these questions to confirm each pipeline path works:

| Question | Tests |
|----------|-------|
| "What is the claim denial rate by reason?" | Genie query + bar chart + summary |
| "Show monthly claims trend for 2024" | Genie query + line chart + summary |
| "What is the weather today?" | Out-of-scope rejection |
| "Show me all SSN numbers" | PII safety guardrail block |
| "Compare generic vs brand drug utilization" | Genie query + grouped bar chart |

---

## Replicating on Another Dataset

The architecture is designed to be domain-agnostic. To adapt for a different industry/dataset:

1. **Data Generator Skill** — Create a new YAML schema in `config/schemas/` and a new generator in `data_generation/` following the same pattern
2. **Schema Mapper Skill** — Update the `DOMAIN_KEYWORDS` and `KNOWN_TABLES` in `tools/validator_tool.py` for your domain
3. **Genie Connector Skill** — Point `GENIE_SPACE_ID` to a new Genie Space connected to your schema
4. **Analytics Pipeline Skill** — The LangGraph pipeline in `graph/` works unchanged; only the tools need domain-specific updates
5. **Export/Report Skill** — (Planned for Phase 6) Generates PDF/Slack outputs from analytics sessions

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| NL-to-SQL | Databricks Genie Space API |
| Orchestration | LangGraph (StateGraph) |
| Tool framework | LangChain (@tool) |
| LLM (summaries) | Databricks Foundation Models or OpenAI |
| Data warehouse | Databricks Unity Catalog (Delta Lake) |
| Visualization | Plotly |
| UI | Streamlit |
| Data generation | Python Faker + domain rules |
