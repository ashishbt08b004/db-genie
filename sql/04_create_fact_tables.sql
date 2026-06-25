-- ════════════════════════════════════════════════════════════════
-- Fact Tables
-- ════════════════════════════════════════════════════════════════

USE CATALOG healthcare_insurance;
USE SCHEMA analytics;

-- ─── Enrollments ───
CREATE OR REPLACE TABLE enrollments (
    enrollment_id                 STRING    NOT NULL COMMENT 'Unique enrollment record ID (e.g., ENR-00000001)',
    member_id                     STRING    NOT NULL COMMENT 'FK to members.member_id',
    plan_id                       STRING    NOT NULL COMMENT 'FK to plan_offerings.plan_id',
    plan_name                     STRING    NOT NULL COMMENT 'Name of the enrolled plan',
    effective_date                DATE      NOT NULL COMMENT 'Coverage start date',
    termination_date              DATE      COMMENT 'Coverage end date (NULL if currently active)',
    enrollment_status             STRING    NOT NULL COMMENT 'Status: Active, Terminated, Cancelled, Lapsed',
    enrollment_source             STRING    NOT NULL COMMENT 'How member enrolled: Open Enrollment, Special, Employer, Marketplace, Medicare, Medicaid',
    subscriber_id                 STRING    NOT NULL COMMENT 'Primary subscriber ID on the policy',
    relationship_to_subscriber    STRING    NOT NULL COMMENT 'Relationship: Self, Spouse, Child, Domestic Partner',
    group_id                      STRING    COMMENT 'Employer group ID (if employer-sponsored)',
    group_name                    STRING    COMMENT 'Employer group name (if employer-sponsored)'
)
USING DELTA
COMMENT 'Member enrollment and eligibility periods linking members to health plans';

-- ─── Medical Claims (Header) ───
CREATE OR REPLACE TABLE medical_claims (
    claim_id                  STRING    NOT NULL COMMENT 'Unique claim identifier (e.g., CLM-000000001)',
    member_id                 STRING    NOT NULL COMMENT 'FK to members.member_id',
    provider_id               STRING    NOT NULL COMMENT 'FK to providers.provider_id (rendering/billing)',
    facility_id               STRING    COMMENT 'FK to facilities.facility_id (if facility-based)',
    claim_type                STRING    NOT NULL COMMENT 'Claim type: Professional or Institutional',
    claim_status              STRING    NOT NULL COMMENT 'Status: Paid, Denied, Pending, Partially Paid, Adjusted',
    service_date              DATE      NOT NULL COMMENT 'Primary date of service',
    admission_date            DATE      COMMENT 'Hospital admission date (inpatient only)',
    discharge_date            DATE      COMMENT 'Hospital discharge date (inpatient only)',
    submission_date           DATE      NOT NULL COMMENT 'Date claim was submitted to payer',
    adjudication_date         DATE      COMMENT 'Date claim was adjudicated/processed',
    primary_diagnosis         STRING    NOT NULL COMMENT 'Primary ICD-10 diagnosis code',
    secondary_diagnosis       STRING    COMMENT 'Secondary ICD-10 diagnosis code',
    diagnosis_category        STRING    NOT NULL COMMENT 'Clinical category of primary diagnosis',
    total_billed_amount       DOUBLE    NOT NULL COMMENT 'Total amount billed by provider in USD',
    total_allowed_amount      DOUBLE    NOT NULL COMMENT 'Total payer-allowed amount in USD',
    total_paid_amount         DOUBLE    NOT NULL COMMENT 'Total amount paid by payer in USD',
    member_liability          DOUBLE    NOT NULL COMMENT 'Total member out-of-pocket cost in USD',
    deductible_applied        DOUBLE    NOT NULL COMMENT 'Amount applied to member deductible in USD',
    copay_applied             DOUBLE    NOT NULL COMMENT 'Copay amount charged to member in USD',
    coinsurance_applied       DOUBLE    NOT NULL COMMENT 'Coinsurance amount charged to member in USD',
    place_of_service          STRING    NOT NULL COMMENT 'Place of service code and description (e.g., 11-Office)',
    referring_provider_id     STRING    COMMENT 'FK to providers.provider_id of referring physician',
    denial_reason             STRING    COMMENT 'Reason for claim denial (if denied)',
    is_readmission            INT       NOT NULL COMMENT '1 if inpatient readmission within 30 days, 0 otherwise',
    drg_code                  STRING    COMMENT 'Diagnosis Related Group code (inpatient only)'
)
USING DELTA
COMMENT 'Medical claim headers with billing, payment, diagnosis, and adjudication details';

-- ─── Claim Lines (Detail) ───
CREATE OR REPLACE TABLE claim_lines (
    claim_line_id             STRING    NOT NULL COMMENT 'Unique claim line ID (e.g., CLL-0000000001)',
    claim_id                  STRING    NOT NULL COMMENT 'FK to medical_claims.claim_id',
    line_number               INT       NOT NULL COMMENT 'Line number within the claim (1, 2, 3...)',
    cpt_code                  STRING    NOT NULL COMMENT 'CPT/HCPCS procedure code',
    cpt_description           STRING    NOT NULL COMMENT 'Description of the procedure performed',
    cpt_category              STRING    NOT NULL COMMENT 'Procedure category: E&M, Surgery, Lab, Radiology, etc.',
    modifier                  STRING    COMMENT 'CPT modifier code (e.g., 25, 26, 59, GT)',
    units                     INT       NOT NULL COMMENT 'Number of units/services performed',
    billed_amount             DOUBLE    NOT NULL COMMENT 'Billed amount for this line in USD',
    allowed_amount            DOUBLE    NOT NULL COMMENT 'Allowed amount for this line in USD',
    paid_amount               DOUBLE    NOT NULL COMMENT 'Paid amount for this line in USD',
    diagnosis_pointer         STRING    NOT NULL COMMENT 'Pointer to claim-level diagnosis (1, 2, etc.)',
    rendering_provider_id     STRING    NOT NULL COMMENT 'FK to providers.provider_id who rendered the service',
    service_date_from         DATE      NOT NULL COMMENT 'Service start date for this line',
    service_date_to           DATE      NOT NULL COMMENT 'Service end date for this line',
    place_of_service          STRING    NOT NULL COMMENT 'Place of service for this line',
    line_status               STRING    NOT NULL COMMENT 'Line adjudication status: Paid, Denied, Pending, etc.'
)
USING DELTA
COMMENT 'Line-level detail for medical claims with procedure codes, charges, and payments';

-- ─── Pharmacy Claims ───
CREATE OR REPLACE TABLE pharmacy_claims (
    rx_claim_id               STRING    NOT NULL COMMENT 'Unique pharmacy claim ID (e.g., RX-00000001)',
    member_id                 STRING    NOT NULL COMMENT 'FK to members.member_id',
    prescriber_provider_id    STRING    NOT NULL COMMENT 'FK to providers.provider_id who prescribed',
    pharmacy_npi              STRING    NOT NULL COMMENT 'NPI of dispensing pharmacy',
    ndc_code                  STRING    NOT NULL COMMENT 'FK to ndc_reference.ndc_code',
    drug_name                 STRING    NOT NULL COMMENT 'Drug name with strength',
    drug_class                STRING    NOT NULL COMMENT 'Therapeutic drug class',
    fill_date                 DATE      NOT NULL COMMENT 'Date prescription was filled',
    days_supply               INT       NOT NULL COMMENT 'Number of days supply dispensed',
    quantity_dispensed        INT       NOT NULL COMMENT 'Total quantity of units dispensed',
    refill_number             INT       NOT NULL COMMENT 'Refill number (0 = original fill)',
    daw_code                  STRING    NOT NULL COMMENT 'Dispense As Written code',
    ingredient_cost           DOUBLE    NOT NULL COMMENT 'Ingredient/drug cost in USD',
    dispensing_fee            DOUBLE    NOT NULL COMMENT 'Pharmacy dispensing fee in USD',
    total_cost                DOUBLE    NOT NULL COMMENT 'Total cost (ingredient + dispensing fee) in USD',
    plan_paid                 DOUBLE    NOT NULL COMMENT 'Amount paid by insurance plan in USD',
    member_paid               DOUBLE    NOT NULL COMMENT 'Total member out-of-pocket in USD',
    copay_amount              DOUBLE    NOT NULL COMMENT 'Copay charged to member in USD',
    deductible_applied        DOUBLE    NOT NULL COMMENT 'Amount applied to Rx deductible in USD',
    is_generic                INT       NOT NULL COMMENT '1 if generic drug dispensed, 0 if brand',
    is_specialty              INT       NOT NULL COMMENT '1 if specialty drug (cost > $1000/fill), 0 otherwise',
    is_mail_order             INT       NOT NULL COMMENT '1 if filled via mail-order pharmacy, 0 if retail',
    prior_auth_required       INT       NOT NULL COMMENT '1 if prior authorization was required, 0 otherwise',
    claim_status              STRING    NOT NULL COMMENT 'Status: Paid, Rejected, Reversed, Pending',
    rejection_code            STRING    COMMENT 'NCPDP rejection code if claim was rejected'
)
USING DELTA
COMMENT 'Prescription drug claims with fill details, costs, and member cost-sharing';

-- ─── Prior Authorizations ───
CREATE OR REPLACE TABLE prior_authorizations (
    auth_id                   STRING    NOT NULL COMMENT 'Unique authorization ID (e.g., AUTH-00000001)',
    member_id                 STRING    NOT NULL COMMENT 'FK to members.member_id',
    requesting_provider_id    STRING    NOT NULL COMMENT 'FK to providers.provider_id who requested auth',
    servicing_provider_id     STRING    NOT NULL COMMENT 'FK to providers.provider_id who will perform service',
    service_type              STRING    NOT NULL COMMENT 'Type of service: Inpatient Admission, Outpatient Surgery, Imaging, etc.',
    primary_diagnosis         STRING    NOT NULL COMMENT 'ICD-10 diagnosis code supporting the authorization',
    urgency                   STRING    NOT NULL COMMENT 'Request urgency: Routine, Urgent, Emergent',
    requested_date            DATE      NOT NULL COMMENT 'Date authorization was requested',
    decision_date             DATE      COMMENT 'Date decision was made (NULL if Pending)',
    expiration_date           DATE      COMMENT 'Date authorization expires (if approved)',
    auth_status               STRING    NOT NULL COMMENT 'Status: Approved, Denied, Partially Approved, Pending, Withdrawn',
    denial_reason             STRING    COMMENT 'Reason for denial (if denied)',
    requested_units           INT       NOT NULL COMMENT 'Number of units/visits/days requested',
    approved_units            INT       NOT NULL COMMENT 'Number of units/visits/days approved',
    review_type               STRING    NOT NULL COMMENT 'Review method: Clinical, Administrative, Peer-to-Peer, Auto-Approved',
    reviewer_notes            STRING    COMMENT 'Clinical reviewer notes on the decision',
    appeal_filed              INT       NOT NULL COMMENT '1 if member/provider filed an appeal, 0 otherwise'
)
USING DELTA
COMMENT 'Prior authorization requests with clinical review decisions and turnaround times';

-- ─── Appeals ───
CREATE OR REPLACE TABLE appeals (
    appeal_id                 STRING    NOT NULL COMMENT 'Unique appeal ID (e.g., APL-0000001)',
    member_id                 STRING    NOT NULL COMMENT 'FK to members.member_id',
    original_claim_id         STRING    COMMENT 'FK to medical_claims.claim_id (if claim appeal)',
    original_auth_id          STRING    COMMENT 'FK to prior_authorizations.auth_id (if auth appeal)',
    appeal_type               STRING    NOT NULL COMMENT 'Type: Claim Denial, Prior Auth Denial, Benefit Dispute, etc.',
    appeal_level              STRING    NOT NULL COMMENT 'Level: First Level Internal, Second Level Internal, External Review',
    appeal_reason             STRING    NOT NULL COMMENT 'Stated reason for the appeal',
    filed_date                DATE      NOT NULL COMMENT 'Date appeal was filed',
    acknowledgement_date      DATE      NOT NULL COMMENT 'Date payer acknowledged receipt of appeal',
    decision_date             DATE      COMMENT 'Date final decision was rendered (NULL if In Review)',
    appeal_status             STRING    NOT NULL COMMENT 'Status: Resolved, In Review, Closed',
    decision_outcome          STRING    COMMENT 'Outcome: Upheld, Overturned, Partially Overturned',
    overturned_amount         DOUBLE    NOT NULL COMMENT 'Dollar amount overturned/recovered in USD',
    expedited                 INT       NOT NULL COMMENT '1 if expedited/urgent appeal, 0 standard',
    external_review           INT       NOT NULL COMMENT '1 if sent to external Independent Review Organization'
)
USING DELTA
COMMENT 'Claim and authorization appeals with outcomes and recovery amounts';

-- ─── Premium Payments ───
CREATE OR REPLACE TABLE premium_payments (
    payment_id                STRING    NOT NULL COMMENT 'Unique payment ID (e.g., PAY-000000001)',
    member_id                 STRING    NOT NULL COMMENT 'FK to members.member_id',
    plan_id                   STRING    NOT NULL COMMENT 'FK to plan_offerings.plan_id',
    billing_month             DATE      NOT NULL COMMENT 'Month the premium is billed for (first of month)',
    premium_amount            DOUBLE    NOT NULL COMMENT 'Full monthly premium amount in USD',
    subsidy_amount            DOUBLE    NOT NULL COMMENT 'Government/employer subsidy amount in USD',
    member_responsibility     DOUBLE    NOT NULL COMMENT 'Net amount owed by member in USD',
    payment_amount            DOUBLE    NOT NULL COMMENT 'Amount actually paid by member in USD',
    payment_date              DATE      COMMENT 'Date payment was received (NULL if unpaid)',
    payment_method            STRING    NOT NULL COMMENT 'Payment method: ACH, Credit Card, Check, Wire, Payroll Deduction',
    payment_status            STRING    NOT NULL COMMENT 'Status: Paid, Paid Late, Unpaid',
    grace_period_flag         INT       NOT NULL COMMENT '1 if payment is in grace period, 0 otherwise',
    late_fee                  DOUBLE    NOT NULL COMMENT 'Late payment fee assessed in USD'
)
USING DELTA
COMMENT 'Monthly premium billing and payment records with subsidy and delinquency tracking';

-- ─── Member Risk Scores ───
CREATE OR REPLACE TABLE member_risk_scores (
    risk_score_id             STRING    NOT NULL COMMENT 'Unique risk score record ID (e.g., RSK-000000001)',
    member_id                 STRING    NOT NULL COMMENT 'FK to members.member_id',
    score_month               DATE      NOT NULL COMMENT 'Month the risk score applies to (first of month)',
    hcc_risk_score            DOUBLE    NOT NULL COMMENT 'HCC risk adjustment score (1.0 = average, >1 = higher risk)',
    risk_category             STRING    NOT NULL COMMENT 'Risk tier: Low, Moderate, High, Very High',
    chronic_condition_count   INT       NOT NULL COMMENT 'Number of active chronic conditions',
    predicted_annual_cost     DOUBLE    NOT NULL COMMENT 'Model-predicted annual healthcare cost in USD',
    er_utilization_flag       INT       NOT NULL COMMENT '1 if high ER utilization predicted, 0 otherwise',
    high_cost_claimant_flag   INT       NOT NULL COMMENT '1 if predicted annual cost > $50K, 0 otherwise',
    care_management_enrolled  INT       NOT NULL COMMENT '1 if enrolled in care management program, 0 otherwise',
    score_model_version       STRING    NOT NULL COMMENT 'Risk model version used (e.g., HCC-V24)'
)
USING DELTA
COMMENT 'Monthly HCC risk adjustment scores with care management flags and cost predictions';

-- ─── Provider Network ───
CREATE OR REPLACE TABLE provider_network (
    network_id                STRING    NOT NULL COMMENT 'Unique network record ID (e.g., NET-0000001)',
    provider_id               STRING    NOT NULL COMMENT 'FK to providers.provider_id',
    plan_id                   STRING    NOT NULL COMMENT 'FK to plan_offerings.plan_id',
    network_status            STRING    NOT NULL COMMENT 'Status: In-Network or Out-of-Network',
    contract_start_date       DATE      NOT NULL COMMENT 'Start date of provider contract with plan',
    contract_end_date         DATE      COMMENT 'End date of contract (NULL if open-ended)',
    fee_schedule_pct          DOUBLE    NOT NULL COMMENT 'Contracted fee schedule as % of Medicare (e.g., 1.10 = 110%)',
    accepting_referrals       INT       NOT NULL COMMENT '1 if accepting referrals under this contract, 0 otherwise',
    tier                      STRING    NOT NULL COMMENT 'Network tier: Tier 1 (preferred), Tier 2, Tier 3'
)
USING DELTA
COMMENT 'Provider-to-plan network participation with contract terms and fee schedules';

-- ─── Grievances ───
CREATE OR REPLACE TABLE grievances (
    grievance_id              STRING    NOT NULL COMMENT 'Unique grievance ID (e.g., GRV-0000001)',
    member_id                 STRING    NOT NULL COMMENT 'FK to members.member_id',
    category                  STRING    NOT NULL COMMENT 'Grievance category: Claim Denial Dispute, Provider Access, Billing, etc.',
    subcategory               STRING    COMMENT 'Detailed subcategory of the grievance',
    filed_date                DATE      NOT NULL COMMENT 'Date grievance was filed',
    resolved_date             DATE      COMMENT 'Date grievance was resolved (NULL if open)',
    status                    STRING    NOT NULL COMMENT 'Status: Resolved, Open, Closed, Escalated',
    priority                  STRING    NOT NULL COMMENT 'Priority level: Low, Medium, High, Critical',
    resolution_type           STRING    COMMENT 'Resolution: Resolved in Favor of Member/Plan, Mutually Resolved, etc.',
    satisfaction_score        INT       COMMENT 'Member satisfaction with resolution (1-5 scale)',
    escalated                 INT       NOT NULL COMMENT '1 if grievance was escalated, 0 otherwise',
    department_responsible    STRING    NOT NULL COMMENT 'Department handling: Claims, Customer Service, UM, Pharmacy, etc.',
    description               STRING    COMMENT 'Free-text description of the grievance'
)
USING DELTA
COMMENT 'Member grievances and complaints with resolution tracking and satisfaction scores';
