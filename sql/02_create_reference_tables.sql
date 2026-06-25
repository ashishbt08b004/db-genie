-- ════════════════════════════════════════════════════════════════
-- Reference / Lookup Tables
-- ════════════════════════════════════════════════════════════════

USE CATALOG healthcare_insurance;
USE SCHEMA analytics;

-- ─── ICD-10 Diagnosis Code Reference ───
CREATE OR REPLACE TABLE icd10_reference (
    icd10_code        STRING    NOT NULL COMMENT 'ICD-10 diagnosis code (e.g., E11.9)',
    description       STRING    NOT NULL COMMENT 'Full description of the diagnosis',
    category          STRING    NOT NULL COMMENT 'Clinical category: Cardiovascular, Endocrine, Respiratory, etc.',
    is_chronic        INT       NOT NULL COMMENT '1 if chronic condition, 0 otherwise',
    hcc_flag          INT       NOT NULL COMMENT '1 if HCC risk-adjustment relevant, 0 otherwise'
)
USING DELTA
COMMENT 'ICD-10-CM diagnosis code reference with clinical categorization and HCC flags';

-- ─── CPT/HCPCS Procedure Code Reference ───
CREATE OR REPLACE TABLE cpt_reference (
    cpt_code              STRING    NOT NULL COMMENT 'CPT/HCPCS procedure code (e.g., 99213)',
    description           STRING    NOT NULL COMMENT 'Full description of the procedure',
    category              STRING    NOT NULL COMMENT 'Service category: E&M, Surgery, Radiology, Lab, etc.',
    avg_allowed_amount    DOUBLE    NOT NULL COMMENT 'Average allowed/contracted amount in USD',
    avg_billed_amount     DOUBLE    NOT NULL COMMENT 'Average billed/charge amount in USD',
    relative_value_units  DOUBLE    NOT NULL COMMENT 'Relative Value Units (RVUs) for the procedure'
)
USING DELTA
COMMENT 'CPT/HCPCS procedure codes with average reimbursement rates and RVUs';

-- ─── NDC Drug Code Reference ───
CREATE OR REPLACE TABLE ndc_reference (
    ndc_code          STRING    NOT NULL COMMENT 'National Drug Code (11-digit format)',
    drug_name         STRING    NOT NULL COMMENT 'Brand/generic drug name with strength',
    drug_class        STRING    NOT NULL COMMENT 'Therapeutic drug class (e.g., Statin, SSRI, Insulin)',
    manufacturer      STRING    NOT NULL COMMENT 'Drug manufacturer name',
    avg_cost          DOUBLE    NOT NULL COMMENT 'Average wholesale cost per fill in USD',
    days_supply       INT       NOT NULL COMMENT 'Standard days supply per fill',
    generic_available INT       NOT NULL COMMENT '1 if generic version available, 0 otherwise',
    specialty_drug    INT       NOT NULL COMMENT '1 if classified as specialty drug (cost > $1000), 0 otherwise'
)
USING DELTA
COMMENT 'National Drug Code reference with cost and classification data';

-- ─── Plan Offerings ───
CREATE OR REPLACE TABLE plan_offerings (
    plan_id               STRING    NOT NULL COMMENT 'Unique plan identifier (e.g., PLN-0001)',
    plan_name             STRING    NOT NULL COMMENT 'Marketing name of the health plan',
    network_type          STRING    NOT NULL COMMENT 'Network type: HMO, PPO, EPO, HDHP, MA-HMO, MA-PPO, Medicaid',
    metal_tier            STRING    NOT NULL COMMENT 'ACA metal tier: Bronze, Silver, Gold, Platinum, MA, Medicaid',
    monthly_premium       DOUBLE    NOT NULL COMMENT 'Monthly premium amount in USD before subsidies',
    annual_deductible     DOUBLE    NOT NULL COMMENT 'Annual individual deductible in USD',
    pcp_copay             DOUBLE    NOT NULL COMMENT 'Primary care physician visit copay in USD',
    specialist_copay      DOUBLE    NOT NULL COMMENT 'Specialist visit copay in USD',
    coinsurance_rate      DOUBLE    NOT NULL COMMENT 'Member coinsurance rate (0.0 to 1.0) after deductible',
    oop_max               INT       NOT NULL COMMENT 'Annual out-of-pocket maximum in USD',
    rx_deductible         INT       NOT NULL COMMENT 'Separate pharmacy deductible in USD',
    rx_copay_generic      INT       NOT NULL COMMENT 'Copay for generic drugs in USD',
    rx_copay_brand        INT       NOT NULL COMMENT 'Copay for brand-name drugs in USD',
    rx_copay_specialty    INT       NOT NULL COMMENT 'Copay for specialty drugs in USD',
    includes_dental       INT       NOT NULL COMMENT '1 if plan includes dental benefits',
    includes_vision       INT       NOT NULL COMMENT '1 if plan includes vision benefits'
)
USING DELTA
COMMENT 'Health insurance plan product offerings with benefit structure details';
