-- ════════════════════════════════════════════════════════════════
-- Sample Analytics Queries for Databricks Genie
-- These demonstrate the types of NL questions the system handles
-- ════════════════════════════════════════════════════════════════

USE CATALOG healthcare_insurance;
USE SCHEMA analytics;

-- ═══════════════════════════════════════
-- 1. CLAIMS ANALYTICS
-- ═══════════════════════════════════════

-- Q: "What is the average claim amount by diagnosis category?"
SELECT
    mc.diagnosis_category,
    COUNT(*) AS claim_count,
    ROUND(AVG(mc.total_billed_amount), 2) AS avg_billed,
    ROUND(AVG(mc.total_allowed_amount), 2) AS avg_allowed,
    ROUND(AVG(mc.total_paid_amount), 2) AS avg_paid,
    ROUND(SUM(mc.total_paid_amount), 2) AS total_paid
FROM medical_claims mc
WHERE mc.claim_status = 'Paid'
GROUP BY mc.diagnosis_category
ORDER BY total_paid DESC;

-- Q: "What is the claim denial rate by denial reason?"
SELECT
    denial_reason,
    COUNT(*) AS denied_claims,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS pct_of_denials
FROM medical_claims
WHERE claim_status = 'Denied'
  AND denial_reason IS NOT NULL
  AND denial_reason != ''
GROUP BY denial_reason
ORDER BY denied_claims DESC;

-- Q: "Show monthly claims trend for the last 2 years"
SELECT
    DATE_TRUNC('month', service_date) AS claim_month,
    COUNT(*) AS total_claims,
    SUM(CASE WHEN claim_status = 'Paid' THEN 1 ELSE 0 END) AS paid_claims,
    SUM(CASE WHEN claim_status = 'Denied' THEN 1 ELSE 0 END) AS denied_claims,
    ROUND(SUM(total_paid_amount), 2) AS total_paid,
    ROUND(AVG(total_paid_amount), 2) AS avg_paid_per_claim
FROM medical_claims
WHERE service_date >= '2024-01-01'
GROUP BY DATE_TRUNC('month', service_date)
ORDER BY claim_month;

-- Q: "What is the average time from submission to adjudication by claim type?"
SELECT
    claim_type,
    claim_status,
    COUNT(*) AS claim_count,
    ROUND(AVG(DATEDIFF(adjudication_date, submission_date)), 1) AS avg_days_to_adjudicate,
    ROUND(PERCENTILE(DATEDIFF(adjudication_date, submission_date), 0.5), 1) AS median_days,
    ROUND(PERCENTILE(DATEDIFF(adjudication_date, submission_date), 0.95), 1) AS p95_days
FROM medical_claims
WHERE adjudication_date IS NOT NULL
GROUP BY claim_type, claim_status
ORDER BY claim_type, claim_status;

-- Q: "What are the top 10 most expensive diagnosis codes?"
SELECT
    mc.primary_diagnosis,
    icd.description AS diagnosis_description,
    icd.category,
    COUNT(*) AS claim_count,
    ROUND(SUM(mc.total_paid_amount), 2) AS total_paid,
    ROUND(AVG(mc.total_paid_amount), 2) AS avg_paid
FROM medical_claims mc
JOIN icd10_reference icd ON mc.primary_diagnosis = icd.icd10_code
WHERE mc.claim_status IN ('Paid', 'Partially Paid')
GROUP BY mc.primary_diagnosis, icd.description, icd.category
ORDER BY total_paid DESC
LIMIT 10;

-- Q: "What is the readmission rate by facility?"
SELECT
    f.facility_name,
    f.facility_type,
    f.state,
    COUNT(*) AS total_inpatient_claims,
    SUM(mc.is_readmission) AS readmissions,
    ROUND(SUM(mc.is_readmission) * 100.0 / COUNT(*), 2) AS readmission_rate_pct
FROM medical_claims mc
JOIN facilities f ON mc.facility_id = f.facility_id
WHERE mc.admission_date IS NOT NULL
GROUP BY f.facility_name, f.facility_type, f.state
HAVING COUNT(*) >= 10
ORDER BY readmission_rate_pct DESC
LIMIT 20;


-- ═══════════════════════════════════════
-- 2. MEMBER ANALYTICS
-- ═══════════════════════════════════════

-- Q: "What is the member distribution by state and plan type?"
SELECT
    m.state,
    po.network_type,
    po.metal_tier,
    COUNT(DISTINCT e.member_id) AS member_count
FROM enrollments e
JOIN members m ON e.member_id = m.member_id
JOIN plan_offerings po ON e.plan_id = po.plan_id
WHERE e.enrollment_status = 'Active'
GROUP BY m.state, po.network_type, po.metal_tier
ORDER BY member_count DESC
LIMIT 25;

-- Q: "Who are the highest cost members?"
SELECT
    m.member_id,
    m.state,
    m.gender,
    FLOOR(DATEDIFF(CURRENT_DATE(), m.date_of_birth) / 365.25) AS age,
    COUNT(DISTINCT mc.claim_id) AS total_claims,
    ROUND(SUM(mc.total_paid_amount), 2) AS total_paid,
    ROUND(SUM(mc.total_paid_amount) / COUNT(DISTINCT mc.claim_id), 2) AS avg_per_claim
FROM members m
JOIN medical_claims mc ON m.member_id = mc.member_id
WHERE mc.claim_status IN ('Paid', 'Partially Paid')
GROUP BY m.member_id, m.state, m.gender, m.date_of_birth
ORDER BY total_paid DESC
LIMIT 20;

-- Q: "What is the risk score distribution across plan types?"
SELECT
    po.plan_name,
    po.network_type,
    mrs.risk_category,
    COUNT(*) AS member_count,
    ROUND(AVG(mrs.hcc_risk_score), 3) AS avg_risk_score,
    ROUND(AVG(mrs.predicted_annual_cost), 2) AS avg_predicted_cost,
    SUM(mrs.care_management_enrolled) AS in_care_mgmt
FROM member_risk_scores mrs
JOIN enrollments e ON mrs.member_id = e.member_id
JOIN plan_offerings po ON e.plan_id = po.plan_id
WHERE mrs.score_month = (SELECT MAX(score_month) FROM member_risk_scores)
GROUP BY po.plan_name, po.network_type, mrs.risk_category
ORDER BY po.plan_name, mrs.risk_category;


-- ═══════════════════════════════════════
-- 3. PHARMACY ANALYTICS
-- ═══════════════════════════════════════

-- Q: "What are the top 10 drugs by total plan spend?"
SELECT
    pc.drug_name,
    pc.drug_class,
    nr.manufacturer,
    COUNT(*) AS total_fills,
    COUNT(DISTINCT pc.member_id) AS unique_members,
    ROUND(SUM(pc.total_cost), 2) AS total_cost,
    ROUND(SUM(pc.plan_paid), 2) AS total_plan_paid,
    ROUND(AVG(pc.total_cost), 2) AS avg_cost_per_fill
FROM pharmacy_claims pc
JOIN ndc_reference nr ON pc.ndc_code = nr.ndc_code
WHERE pc.claim_status = 'Paid'
GROUP BY pc.drug_name, pc.drug_class, nr.manufacturer
ORDER BY total_plan_paid DESC
LIMIT 10;

-- Q: "What is the generic vs brand utilization rate?"
SELECT
    CASE WHEN is_generic = 1 THEN 'Generic' ELSE 'Brand' END AS drug_type,
    COUNT(*) AS total_fills,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS pct_of_fills,
    ROUND(SUM(total_cost), 2) AS total_cost,
    ROUND(SUM(plan_paid), 2) AS total_plan_paid,
    ROUND(AVG(member_paid), 2) AS avg_member_copay
FROM pharmacy_claims
WHERE claim_status = 'Paid'
GROUP BY is_generic;

-- Q: "What is the specialty drug spend trend?"
SELECT
    DATE_TRUNC('quarter', fill_date) AS quarter,
    COUNT(*) AS specialty_fills,
    COUNT(DISTINCT member_id) AS unique_patients,
    ROUND(SUM(total_cost), 2) AS total_cost,
    ROUND(SUM(plan_paid), 2) AS plan_paid,
    ROUND(AVG(total_cost), 2) AS avg_cost_per_fill
FROM pharmacy_claims
WHERE is_specialty = 1
  AND claim_status = 'Paid'
GROUP BY DATE_TRUNC('quarter', fill_date)
ORDER BY quarter;


-- ═══════════════════════════════════════
-- 4. AUTHORIZATION & APPEALS
-- ═══════════════════════════════════════

-- Q: "What is the prior authorization approval rate by service type?"
SELECT
    service_type,
    COUNT(*) AS total_requests,
    SUM(CASE WHEN auth_status = 'Approved' THEN 1 ELSE 0 END) AS approved,
    SUM(CASE WHEN auth_status = 'Denied' THEN 1 ELSE 0 END) AS denied,
    SUM(CASE WHEN auth_status = 'Partially Approved' THEN 1 ELSE 0 END) AS partial,
    ROUND(SUM(CASE WHEN auth_status = 'Approved' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS approval_rate_pct,
    ROUND(AVG(DATEDIFF(decision_date, requested_date)), 1) AS avg_turnaround_days
FROM prior_authorizations
WHERE auth_status != 'Pending'
GROUP BY service_type
ORDER BY total_requests DESC;

-- Q: "What percentage of denied authorizations are appealed, and what is the overturn rate?"
SELECT
    pa.service_type,
    COUNT(DISTINCT pa.auth_id) AS denied_auths,
    COUNT(DISTINCT a.appeal_id) AS appeals_filed,
    ROUND(COUNT(DISTINCT a.appeal_id) * 100.0 / NULLIF(COUNT(DISTINCT pa.auth_id), 0), 2) AS appeal_rate_pct,
    SUM(CASE WHEN a.decision_outcome LIKE '%Overturned%' THEN 1 ELSE 0 END) AS overturned,
    ROUND(SUM(CASE WHEN a.decision_outcome LIKE '%Overturned%' THEN 1 ELSE 0 END) * 100.0
          / NULLIF(COUNT(DISTINCT a.appeal_id), 0), 2) AS overturn_rate_pct
FROM prior_authorizations pa
LEFT JOIN appeals a ON pa.auth_id = a.original_auth_id
WHERE pa.auth_status = 'Denied'
GROUP BY pa.service_type
ORDER BY denied_auths DESC;


-- ═══════════════════════════════════════
-- 5. FINANCIAL / PREMIUM ANALYTICS
-- ═══════════════════════════════════════

-- Q: "What is the premium collection rate by plan?"
SELECT
    po.plan_name,
    po.network_type,
    COUNT(*) AS total_billing_periods,
    SUM(CASE WHEN pp.payment_status = 'Paid' THEN 1 ELSE 0 END) AS on_time_payments,
    SUM(CASE WHEN pp.payment_status = 'Paid Late' THEN 1 ELSE 0 END) AS late_payments,
    SUM(CASE WHEN pp.payment_status = 'Unpaid' THEN 1 ELSE 0 END) AS missed_payments,
    ROUND(SUM(pp.payment_amount), 2) AS total_collected,
    ROUND(SUM(pp.member_responsibility), 2) AS total_owed,
    ROUND(SUM(pp.payment_amount) * 100.0 / NULLIF(SUM(pp.member_responsibility), 0), 2) AS collection_rate_pct
FROM premium_payments pp
JOIN plan_offerings po ON pp.plan_id = po.plan_id
GROUP BY po.plan_name, po.network_type
ORDER BY collection_rate_pct ASC;

-- Q: "What is the medical loss ratio by plan type?"
-- (Total claims paid / Total premiums collected)
SELECT
    po.network_type,
    po.metal_tier,
    ROUND(SUM(pp.payment_amount), 2) AS total_premiums_collected,
    claims_by_plan.total_claims_paid,
    ROUND(claims_by_plan.total_claims_paid * 100.0 / NULLIF(SUM(pp.payment_amount), 0), 2) AS medical_loss_ratio_pct
FROM premium_payments pp
JOIN plan_offerings po ON pp.plan_id = po.plan_id
JOIN (
    SELECT
        e.plan_id,
        ROUND(SUM(mc.total_paid_amount), 2) AS total_claims_paid
    FROM medical_claims mc
    JOIN enrollments e ON mc.member_id = e.member_id
    WHERE mc.claim_status IN ('Paid', 'Partially Paid')
    GROUP BY e.plan_id
) claims_by_plan ON po.plan_id = claims_by_plan.plan_id
GROUP BY po.network_type, po.metal_tier, claims_by_plan.total_claims_paid
ORDER BY medical_loss_ratio_pct DESC;


-- ═══════════════════════════════════════
-- 6. PROVIDER ANALYTICS
-- ═══════════════════════════════════════

-- Q: "Which providers have the highest claim volume and average payment?"
SELECT
    p.provider_id,
    CONCAT(p.first_name, ' ', p.last_name, ', ', p.credential) AS provider_name,
    p.specialty,
    p.state,
    COUNT(DISTINCT mc.claim_id) AS total_claims,
    ROUND(SUM(mc.total_paid_amount), 2) AS total_paid,
    ROUND(AVG(mc.total_paid_amount), 2) AS avg_paid_per_claim
FROM providers p
JOIN medical_claims mc ON p.provider_id = mc.provider_id
WHERE mc.claim_status IN ('Paid', 'Partially Paid')
GROUP BY p.provider_id, p.first_name, p.last_name, p.credential, p.specialty, p.state
ORDER BY total_paid DESC
LIMIT 20;

-- Q: "What is the network adequacy by state and specialty?"
SELECT
    p.state,
    p.specialty,
    COUNT(DISTINCT p.provider_id) AS total_providers,
    SUM(p.accepting_new_patients) AS accepting_new,
    SUM(p.telehealth_available) AS telehealth_enabled,
    ROUND(SUM(p.accepting_new_patients) * 100.0 / COUNT(*), 2) AS pct_accepting
FROM providers p
JOIN provider_network pn ON p.provider_id = pn.provider_id
WHERE pn.network_status = 'In-Network'
GROUP BY p.state, p.specialty
ORDER BY p.state, p.specialty;


-- ═══════════════════════════════════════
-- 7. GRIEVANCES & QUALITY
-- ═══════════════════════════════════════

-- Q: "What are the top grievance categories and average resolution time?"
SELECT
    category,
    COUNT(*) AS total_grievances,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS pct_of_total,
    ROUND(AVG(DATEDIFF(resolved_date, filed_date)), 1) AS avg_resolution_days,
    ROUND(AVG(satisfaction_score), 2) AS avg_satisfaction,
    SUM(escalated) AS escalated_count
FROM grievances
WHERE status IN ('Resolved', 'Closed')
GROUP BY category
ORDER BY total_grievances DESC;

-- Q: "Show me the grievance trend by month and priority"
SELECT
    DATE_TRUNC('month', filed_date) AS month,
    priority,
    COUNT(*) AS grievance_count,
    SUM(escalated) AS escalated_count
FROM grievances
GROUP BY DATE_TRUNC('month', filed_date), priority
ORDER BY month, priority;
