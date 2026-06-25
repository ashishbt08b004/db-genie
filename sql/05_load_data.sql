%sql
USE CATALOG healthcare_insurance;
USE SCHEMA analytics;

-- ─── Create a Volume for raw data (if not exists) ───


-- Set the base path (update this if your files are elsewhere)
-- For DBFS: 'dbfs:/FileStore/healthcare_insurance/'
-- For Volumes: '/Volumes/healthcare_insurance/analytics/raw_data/'

-- ════════════════════════════════════════════
-- REFERENCE TABLES
-- ════════════════════════════════════════════

INSERT INTO icd10_reference
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/icd10_reference.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO cpt_reference
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/cpt_reference.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO ndc_reference
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/ndc_reference.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO plan_offerings
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/plan_offerings.csv', format => 'csv', header => true, multiLine => true);

-- ════════════════════════════════════════════
-- DIMENSION TABLES
-- ════════════════════════════════════════════

INSERT INTO members
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/members.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO providers
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/providers.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO facilities
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/facilities.csv', format => 'csv', header => true, multiLine => true);

-- ════════════════════════════════════════════
-- FACT TABLES
-- ════════════════════════════════════════════

INSERT INTO enrollments
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/enrollments.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO medical_claims
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/medical_claims.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO claim_lines
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/claim_lines.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO pharmacy_claims
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/pharmacy_claims.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO prior_authorizations
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/prior_authorizations.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO appeals
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/appeals.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO premium_payments
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/premium_payments.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO member_risk_scores
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/member_risk_scores.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO provider_network
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/provider_network.csv', format => 'csv', header => true, multiLine => true);

INSERT INTO grievances
SELECT * EXCEPT(_rescued_data) FROM read_files('/Volumes/healthcare_insurance/analytics/raw_data/grievances.csv', format => 'csv', header => true, multiLine => true);

-- ════════════════════════════════════════════
-- VERIFY ROW COUNTS
-- ════════════════════════════════════════════

SELECT 'icd10_reference' AS table_name, COUNT(*) AS row_count FROM icd10_reference
UNION ALL SELECT 'cpt_reference', COUNT(*) FROM cpt_reference
UNION ALL SELECT 'ndc_reference', COUNT(*) FROM ndc_reference
UNION ALL SELECT 'plan_offerings', COUNT(*) FROM plan_offerings
UNION ALL SELECT 'members', COUNT(*) FROM members
UNION ALL SELECT 'providers', COUNT(*) FROM providers
UNION ALL SELECT 'facilities', COUNT(*) FROM facilities
UNION ALL SELECT 'enrollments', COUNT(*) FROM enrollments
UNION ALL SELECT 'medical_claims', COUNT(*) FROM medical_claims
UNION ALL SELECT 'claim_lines', COUNT(*) FROM claim_lines
UNION ALL SELECT 'pharmacy_claims', COUNT(*) FROM pharmacy_claims
UNION ALL SELECT 'prior_authorizations', COUNT(*) FROM prior_authorizations
UNION ALL SELECT 'appeals', COUNT(*) FROM appeals
UNION ALL SELECT 'premium_payments', COUNT(*) FROM premium_payments
UNION ALL SELECT 'member_risk_scores', COUNT(*) FROM member_risk_scores
UNION ALL SELECT 'provider_network', COUNT(*) FROM provider_network
UNION ALL SELECT 'grievances', COUNT(*) FROM grievances
ORDER BY table_name;