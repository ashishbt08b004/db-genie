# DB-Genie Architecture

## High-Level System Architecture

```mermaid
flowchart TB
    subgraph UserLayer["User Interface"]
        UI[Streamlit Chat App]
    end

    subgraph Orchestration["LangGraph Orchestration"]
        Router[Intent Router Node]
        QueryGen[Query Generation Node]
        GenieTool[Genie Tool Node]
        Viz[Visualization Node]
        Summary[Summarization Node]
        Guard[Guardrails Node]
    end

    subgraph LangChainTools["LangChain Tool Layer"]
        GenieAPI[Databricks Genie\nSpace API Tool]
        ChartTool[Chart Generation\nTool]
        LLMTool[LLM Summarizer\nTool]
        ValidatorTool[Schema Validator\nTool]
    end

    subgraph Databricks["Databricks Platform"]
        GenieSpace[Genie Space]
        UC[Unity Catalog]
        subgraph Data["Healthcare Insurance Data"]
            Claims[Claims Table]
            Members[Members Table]
            Providers[Providers Table]
            Policies[Policies Table]
            Auth[Authorizations Table]
        end
    end

    subgraph Skills["Reusable Skills"]
        S1[Data Generator Skill]
        S2[Schema Mapper Skill]
        S3[Genie Connector Skill]
        S4[Analytics Pipeline Skill]
        S5[Export / Report Skill]
    end

    UI -->|NL Question| Router
    Router -->|Analytics| QueryGen
    Router -->|Summary| Summary
    Router -->|Guardrail Check| Guard
    QueryGen --> GenieTool
    GenieTool --> GenieAPI
    GenieAPI --> GenieSpace
    GenieSpace --> UC
    UC --> Data
    GenieTool -->|Results| Viz
    Viz --> ChartTool
    Summary --> LLMTool
    Guard --> ValidatorTool
    Viz -->|Chart + Data| UI
    Summary -->|Insight| UI

    Skills -.->|Plug into any dataset| Orchestration
    S1 -.-> Data
    S2 -.-> UC
    S3 -.-> GenieAPI
    S4 -.-> Orchestration
    S5 -.-> UI

    style UserLayer fill:#e8f4f8,stroke:#2196F3
    style Orchestration fill:#fff3e0,stroke:#FF9800
    style LangChainTools fill:#e8f5e9,stroke:#4CAF50
    style Databricks fill:#fce4ec,stroke:#E91E63
    style Skills fill:#f3e5f5,stroke:#9C27B0
```

## LangGraph Pipeline Flow

```mermaid
stateDiagram-v2
    [*] --> Validate
    Validate --> ClassifyIntent: Valid
    Validate --> Rejection: Invalid / Unsafe

    ClassifyIntent --> GenieQuery: analytics
    ClassifyIntent --> GenieQuery: summary_only

    GenieQuery --> Chart: Data returned
    GenieQuery --> SummaryOnly: No data rows
    GenieQuery --> ErrorResponse: Error / Timeout

    Chart --> Summary
    Summary --> [*]
    SummaryOnly --> [*]
    Rejection --> [*]
    ErrorResponse --> [*]
```

## Data Model (Entity Relationship)

```mermaid
erDiagram
    MEMBERS ||--o{ ENROLLMENTS : "enrolls in"
    MEMBERS ||--o{ MEDICAL_CLAIMS : "submits"
    MEMBERS ||--o{ PHARMACY_CLAIMS : "fills"
    MEMBERS ||--o{ PRIOR_AUTHORIZATIONS : "requests"
    MEMBERS ||--o{ APPEALS : "files"
    MEMBERS ||--o{ PREMIUM_PAYMENTS : "pays"
    MEMBERS ||--o{ MEMBER_RISK_SCORES : "scored"
    MEMBERS ||--o{ GRIEVANCES : "files"

    PROVIDERS ||--o{ MEDICAL_CLAIMS : "renders"
    PROVIDERS ||--o{ PRIOR_AUTHORIZATIONS : "requests"
    PROVIDERS ||--o{ PROVIDER_NETWORK : "participates"
    PROVIDERS ||--o{ PHARMACY_CLAIMS : "prescribes"

    FACILITIES ||--o{ MEDICAL_CLAIMS : "hosts"

    PLAN_OFFERINGS ||--o{ ENROLLMENTS : "covers"
    PLAN_OFFERINGS ||--o{ PREMIUM_PAYMENTS : "billed under"
    PLAN_OFFERINGS ||--o{ PROVIDER_NETWORK : "contracts"

    MEDICAL_CLAIMS ||--o{ CLAIM_LINES : "contains"
    MEDICAL_CLAIMS ||--o{ APPEALS : "appealed via"

    PRIOR_AUTHORIZATIONS ||--o{ APPEALS : "appealed via"

    ICD10_REFERENCE ||--o{ MEDICAL_CLAIMS : "diagnoses"
    ICD10_REFERENCE ||--o{ PRIOR_AUTHORIZATIONS : "justifies"
    CPT_REFERENCE ||--o{ CLAIM_LINES : "procedures"
    NDC_REFERENCE ||--o{ PHARMACY_CLAIMS : "drugs"

    MEMBERS {
        string member_id PK
        string first_name
        string last_name
        date date_of_birth
        string gender
        string state
        string race_ethnicity
        string employment_status
    }

    PROVIDERS {
        string provider_id PK
        string npi
        string specialty
        string credential
        string state
        int telehealth_available
    }

    FACILITIES {
        string facility_id PK
        string facility_type
        int bed_count
        string trauma_level
    }

    PLAN_OFFERINGS {
        string plan_id PK
        string plan_name
        string network_type
        string metal_tier
        double monthly_premium
        double annual_deductible
    }

    MEDICAL_CLAIMS {
        string claim_id PK
        string member_id FK
        string provider_id FK
        string facility_id FK
        string claim_status
        date service_date
        string primary_diagnosis
        double total_billed_amount
        double total_paid_amount
        string denial_reason
    }

    CLAIM_LINES {
        string claim_line_id PK
        string claim_id FK
        string cpt_code
        int units
        double billed_amount
        double paid_amount
    }

    PHARMACY_CLAIMS {
        string rx_claim_id PK
        string member_id FK
        string ndc_code
        string drug_name
        double total_cost
        double plan_paid
        int is_generic
        int is_specialty
    }

    ENROLLMENTS {
        string enrollment_id PK
        string member_id FK
        string plan_id FK
        date effective_date
        date termination_date
        string enrollment_status
    }

    PRIOR_AUTHORIZATIONS {
        string auth_id PK
        string member_id FK
        string service_type
        string auth_status
        string denial_reason
        int requested_units
        int approved_units
    }

    APPEALS {
        string appeal_id PK
        string member_id FK
        string original_claim_id FK
        string original_auth_id FK
        string appeal_level
        string decision_outcome
        double overturned_amount
    }

    PREMIUM_PAYMENTS {
        string payment_id PK
        string member_id FK
        string plan_id FK
        date billing_month
        double premium_amount
        double subsidy_amount
        string payment_status
    }

    MEMBER_RISK_SCORES {
        string risk_score_id PK
        string member_id FK
        date score_month
        double hcc_risk_score
        string risk_category
        double predicted_annual_cost
    }

    PROVIDER_NETWORK {
        string network_id PK
        string provider_id FK
        string plan_id FK
        string network_status
        string tier
        double fee_schedule_pct
    }

    GRIEVANCES {
        string grievance_id PK
        string member_id FK
        string category
        string priority
        string status
        int satisfaction_score
    }

    ICD10_REFERENCE {
        string icd10_code PK
        string description
        string category
        int is_chronic
        int hcc_flag
    }

    CPT_REFERENCE {
        string cpt_code PK
        string description
        string category
        double avg_allowed_amount
    }

    NDC_REFERENCE {
        string ndc_code PK
        string drug_name
        string drug_class
        string manufacturer
        int specialty_drug
    }
```

## Query Flow Example

```mermaid
sequenceDiagram
    participant U as User
    participant S as Streamlit
    participant G as LangGraph
    participant V as Validator
    participant GE as Genie API
    participant DB as Databricks SQL
    participant C as Chart Tool
    participant LLM as Anthropic Claude

    U->>S: "Total paid for chronic conditions by plan type?"
    S->>G: run_question(question)
    G->>V: validate_question()
    V-->>G: valid=true, keywords=[paid, plan, chronic]

    G->>G: classify_intent() -> "analytics"

    G->>GE: POST /start-conversation
    GE-->>G: conversation_id, message_id

    loop Poll until COMPLETED
        G->>GE: GET /messages/{id}
        GE-->>G: status=EXECUTING_QUERY
    end

    GE-->>G: status=COMPLETED, SQL, attachment_id
    G->>GE: GET /query-result/{attachment_id}
    GE->>DB: Execute JOIN query
    DB-->>GE: Result rows
    GE-->>G: columns + data_array

    G->>C: generate_chart(data, question)
    C-->>G: Plotly JSON (bar chart)

    G->>LLM: summarize_results(question, sql, data)
    LLM-->>G: Executive narrative

    G-->>S: {chart_json, narrative, sql, data}
    S-->>U: Render chart + summary + SQL panel
```

## Component Dependencies

```mermaid
flowchart LR
    subgraph External
        DB[(Databricks)]
        Claude[Anthropic Claude]
    end

    subgraph App
        ST[Streamlit]
        LG[LangGraph]
        LC[LangChain Tools]
    end

    subgraph Data
        CSV[Generated CSVs]
        Delta[Delta Tables]
    end

    ST --> LG
    LG --> LC
    LC -->|Genie API| DB
    LC -->|Summaries| Claude
    CSV -->|COPY INTO| Delta
    Delta --> DB

    style External fill:#f9f,stroke:#333
    style App fill:#bbf,stroke:#333
    style Data fill:#bfb,stroke:#333
```
