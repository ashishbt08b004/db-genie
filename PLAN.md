# DB-Genie: NLP-Based Healthcare Insurance Analytics

## Architecture Diagram
[Open in Mermaid Editor](https://l.mermaid.ai/KOUeB2)

---

## Phase 1: Data Foundation (Week 1)

### 1.1 Generate Synthetic Healthcare Insurance Data
Generate realistic dummy data for 5 core tables in Databricks Unity Catalog:

| Table | Key Columns | Volume |
|-------|------------|--------|
| **members** | member_id, name, dob, gender, plan_type, state, enrollment_date, risk_score | 50K rows |
| **claims** | claim_id, member_id, provider_id, diagnosis_code (ICD-10), procedure_code (CPT), claim_amount, paid_amount, claim_status, service_date, submission_date | 500K rows |
| **providers** | provider_id, name, specialty, npi, network_status, state, facility_type | 5K rows |
| **policies** | policy_id, member_id, plan_name, premium, deductible, copay, effective_date, termination_date, coverage_type | 60K rows |
| **authorizations** | auth_id, member_id, provider_id, service_type, auth_status, requested_date, decision_date, denial_reason | 100K rows |

**Tools**: Databricks notebooks + `Faker` library + domain-specific rules for ICD-10/CPT codes.

### 1.2 Register in Unity Catalog
- Create catalog: `healthcare_insurance`
- Create schema: `analytics`
- Register all tables with proper column descriptions (critical for Genie accuracy)
- Add table comments describing business context

---

## Phase 2: Databricks Genie Space Setup (Week 1-2)

### 2.1 Create Genie Space
- Point Genie Space to `healthcare_insurance.analytics` schema
- Add **sample questions** to train Genie:
  - "What is the average claim amount by diagnosis code?"
  - "Show me the top 10 providers by total paid amount"
  - "What is the denial rate by authorization type?"
  - "How many members are enrolled in each plan type?"
  - "What is the monthly claims trend for the last 12 months?"
- Add **instructions** for domain terminology (e.g., "denial rate = denied claims / total claims")

### 2.2 Validate Genie Space API Access
- Test the Genie Space REST API endpoints:
  - `POST /api/2.0/genie/spaces/{space_id}/start-conversation`
  - `POST /api/2.0/genie/spaces/{space_id}/conversations/{conversation_id}/messages`
  - `GET /api/2.0/genie/spaces/{space_id}/conversations/{conversation_id}/messages/{message_id}`

---

## Phase 3: LangChain Tool Layer (Week 2)

### 3.1 Databricks Genie Tool
```python
# tools/genie_tool.py
class DatabricksGenieTool(BaseTool):
    """Sends NL question to Genie Space, polls for result, returns SQL + data."""
    name = "databricks_genie"
    description = "Query healthcare insurance data using natural language"
```

### 3.2 Chart Generation Tool
```python
# tools/chart_tool.py
class ChartGenerationTool(BaseTool):
    """Takes query results and generates Plotly/Matplotlib visualizations."""
    name = "chart_generator"
    description = "Generate charts from tabular data"
```

### 3.3 LLM Summarizer Tool
```python
# tools/summary_tool.py
class LLMSummarizerTool(BaseTool):
    """Generates executive-style narrative summaries from data results."""
    name = "llm_summarizer"
    description = "Summarize data insights in natural language"
```

### 3.4 Schema Validator Tool
```python
# tools/validator_tool.py
class SchemaValidatorTool(BaseTool):
    """Validates that user questions map to known schema entities."""
    name = "schema_validator"
    description = "Validate questions against available data schema"
```

---

## Phase 4: LangGraph Orchestration (Week 2-3)

### 4.1 Graph Nodes

```
START --> intent_router
intent_router --> query_generation    [if analytics question]
intent_router --> summarization       [if summary request]
intent_router --> guardrails          [if needs validation]
query_generation --> genie_execution
genie_execution --> visualization
visualization --> END
summarization --> END
guardrails --> query_generation       [if valid]
guardrails --> END                    [if rejected]
```

### 4.2 State Schema
```python
class AnalyticsState(TypedDict):
    user_question: str
    intent: str                    # "analytics" | "summary" | "comparison"
    genie_sql: Optional[str]
    query_results: Optional[pd.DataFrame]
    chart: Optional[str]           # base64 encoded chart
    narrative: Optional[str]
    error: Optional[str]
    conversation_id: Optional[str] # Genie conversation tracking
```

### 4.3 Conditional Routing
- **Intent Router**: Classifies user question into analytics / summary / comparison / out-of-scope
- **Guardrails Node**: Blocks PII queries, enforces HIPAA-relevant constraints, validates schema coverage

---

## Phase 5: UI & Integration (Week 3)

### 5.1 Streamlit App
- Chat-style interface for NL questions
- Auto-rendering of charts inline
- SQL transparency panel (show Genie-generated SQL)
- Conversation history sidebar

### 5.2 Sample User Flows
1. **Claims Analytics**: "What's the average claim processing time by state?" -> SQL -> bar chart + narrative
2. **Denial Analysis**: "Show me denial reasons for prior authorizations last quarter" -> SQL -> pie chart + summary
3. **Member Insights**: "Which plan type has the highest risk score members?" -> SQL -> table + insight
4. **Trend Analysis**: "How have monthly premiums trended year over year?" -> SQL -> line chart + commentary

---

## Phase 6: Reusable Skills (Week 3-4)

### Skill 1: Data Generator (`skills/data_generator/`)
- **Purpose**: Generate synthetic domain-specific data for any industry
- **Interface**: Takes a YAML schema config, outputs Databricks tables
- **Reuse**: Swap `healthcare_insurance_schema.yaml` for `retail_schema.yaml`

### Skill 2: Schema Mapper (`skills/schema_mapper/`)
- **Purpose**: Map new dataset schemas to Genie Space + Unity Catalog
- **Interface**: Reads table metadata, generates Genie instructions & sample questions
- **Reuse**: Auto-configures Genie for any new domain

### Skill 3: Genie Connector (`skills/genie_connector/`)
- **Purpose**: Abstracted Databricks Genie API client with retry, polling, error handling
- **Interface**: `ask(question) -> GenieResult(sql, data, status)`
- **Reuse**: Drop-in for any Genie Space integration

### Skill 4: Analytics Pipeline (`skills/analytics_pipeline/`)
- **Purpose**: Preconfigured LangGraph graph with intent routing, Genie execution, charting
- **Interface**: `pipeline.run(question) -> AnalyticsResponse`
- **Reuse**: Plug in different tools/Genie spaces, same orchestration pattern

### Skill 5: Export / Report (`skills/export_report/`)
- **Purpose**: Export analytics sessions as PDF reports or Slack summaries
- **Interface**: Takes conversation history, generates formatted output
- **Reuse**: Attach to any analytics pipeline

---

## Project Structure

```
db-genie/
├── PLAN.md
├── requirements.txt
├── config/
│   ├── settings.py              # Databricks host, tokens, space IDs
│   └── schemas/
│       └── healthcare_insurance.yaml
├── data_generation/
│   ├── generate_all.py          # Orchestrates all table generation
│   ├── generators/
│   │   ├── members.py
│   │   ├── claims.py
│   │   ├── providers.py
│   │   ├── policies.py
│   │   └── authorizations.py
│   └── reference/
│       ├── icd10_codes.csv
│       └── cpt_codes.csv
├── tools/
│   ├── genie_tool.py
│   ├── chart_tool.py
│   ├── summary_tool.py
│   └── validator_tool.py
├── graph/
│   ├── state.py                 # AnalyticsState definition
│   ├── nodes.py                 # All graph node functions
│   ├── edges.py                 # Conditional edge logic
│   └── pipeline.py              # Compiled LangGraph graph
├── skills/
│   ├── data_generator/
│   ├── schema_mapper/
│   ├── genie_connector/
│   ├── analytics_pipeline/
│   └── export_report/
├── app/
│   └── streamlit_app.py
└── notebooks/
    ├── 01_data_generation.py    # Databricks notebook
    ├── 02_genie_space_setup.py
    └── 03_demo_queries.py
```

---

## Key Dependencies

```
langchain>=0.3
langgraph>=0.2
databricks-sdk
streamlit
plotly
pandas
faker
pyyaml
```

---

## Risks & Mitigations

| Risk | Mitigation |
|------|-----------|
| Genie SQL accuracy on complex joins | Add detailed column descriptions + sample questions to Genie Space |
| Genie API latency (polling-based) | Async polling with configurable timeout; cache frequent queries |
| HIPAA concerns with dummy data | Ensure Faker generates fully synthetic data; no real PHI |
| LangGraph state complexity | Keep state flat; use clear TypedDict schema |
| Reusability across domains | YAML-driven schema configs; abstract Genie interaction |
