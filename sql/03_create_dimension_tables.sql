-- ════════════════════════════════════════════════════════════════
-- Dimension Tables
-- ════════════════════════════════════════════════════════════════

USE CATALOG healthcare_insurance;
USE SCHEMA analytics;

-- ─── Members ───
CREATE OR REPLACE TABLE members (
    member_id             STRING    NOT NULL COMMENT 'Unique member identifier (e.g., MBR-0000001)',
    first_name            STRING    NOT NULL COMMENT 'Member first name',
    last_name             STRING    NOT NULL COMMENT 'Member last name',
    date_of_birth         DATE      NOT NULL COMMENT 'Member date of birth',
    gender                STRING    NOT NULL COMMENT 'Gender: M, F, or X',
    ssn_last4             STRING    NOT NULL COMMENT 'Last 4 digits of SSN (masked)',
    address_line1         STRING    COMMENT 'Street address',
    city                  STRING    COMMENT 'City',
    state                 STRING    NOT NULL COMMENT 'US state abbreviation (e.g., CA, TX, NY)',
    zip_code              STRING    COMMENT 'ZIP code',
    phone                 STRING    COMMENT 'Contact phone number',
    email                 STRING    COMMENT 'Email address',
    race_ethnicity        STRING    COMMENT 'Self-reported race/ethnicity',
    primary_language      STRING    COMMENT 'Primary spoken language',
    marital_status        STRING    COMMENT 'Marital status: Single, Married, Divorced, Widowed, Domestic Partner',
    employment_status     STRING    COMMENT 'Employment: Employed Full-Time, Part-Time, Retired, etc.',
    created_date          DATE      NOT NULL COMMENT 'Date member record was created in the system'
)
USING DELTA
COMMENT 'Health plan members with demographics, contact info, and socioeconomic attributes';

-- ─── Providers ───
CREATE OR REPLACE TABLE providers (
    provider_id               STRING    NOT NULL COMMENT 'Unique provider identifier (e.g., PRV-000001)',
    npi                       STRING    NOT NULL COMMENT 'National Provider Identifier (10-digit)',
    first_name                STRING    NOT NULL COMMENT 'Provider first name',
    last_name                 STRING    NOT NULL COMMENT 'Provider last name',
    specialty                 STRING    NOT NULL COMMENT 'Medical specialty (e.g., Cardiology, Family Medicine)',
    credential                STRING    NOT NULL COMMENT 'Professional credential: MD, DO, NP, PA, etc.',
    practice_name             STRING    COMMENT 'Name of the medical practice or group',
    address_line1             STRING    COMMENT 'Practice street address',
    city                      STRING    COMMENT 'Practice city',
    state                     STRING    NOT NULL COMMENT 'Practice US state abbreviation',
    zip_code                  STRING    COMMENT 'Practice ZIP code',
    phone                     STRING    COMMENT 'Practice phone number',
    accepting_new_patients    INT       NOT NULL COMMENT '1 if accepting new patients, 0 otherwise',
    gender                    STRING    NOT NULL COMMENT 'Provider gender: M or F',
    years_in_practice         INT       NOT NULL COMMENT 'Number of years in medical practice',
    board_certified           INT       NOT NULL COMMENT '1 if board certified in specialty, 0 otherwise',
    telehealth_available      INT       NOT NULL COMMENT '1 if offers telehealth visits, 0 otherwise'
)
USING DELTA
COMMENT 'Healthcare providers including physicians, NPs, and PAs with practice details';

-- ─── Facilities ───
CREATE OR REPLACE TABLE facilities (
    facility_id           STRING    NOT NULL COMMENT 'Unique facility identifier (e.g., FAC-00001)',
    facility_name         STRING    NOT NULL COMMENT 'Full name of the healthcare facility',
    facility_type         STRING    NOT NULL COMMENT 'Type: Acute Care Hospital, ASC, Urgent Care, SNF, etc.',
    npi                   STRING    NOT NULL COMMENT 'Facility NPI (10-digit)',
    address_line1         STRING    COMMENT 'Facility street address',
    city                  STRING    COMMENT 'Facility city',
    state                 STRING    NOT NULL COMMENT 'Facility US state abbreviation',
    zip_code              STRING    COMMENT 'Facility ZIP code',
    phone                 STRING    COMMENT 'Facility phone number',
    bed_count             INT       NOT NULL COMMENT 'Number of licensed beds (0 for non-hospital facilities)',
    trauma_level          STRING    COMMENT 'Trauma center designation: I, II, III, IV, or None',
    teaching_hospital     INT       NOT NULL COMMENT '1 if teaching/academic medical center, 0 otherwise',
    emergency_services    INT       NOT NULL COMMENT '1 if has emergency department, 0 otherwise',
    icu_available         INT       NOT NULL COMMENT '1 if has ICU beds, 0 otherwise'
)
USING DELTA
COMMENT 'Healthcare facilities including hospitals, ambulatory centers, SNFs, and clinics';
