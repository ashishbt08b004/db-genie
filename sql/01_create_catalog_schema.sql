-- ════════════════════════════════════════════════════════════════
-- Healthcare Insurance Analytics - Catalog & Schema Setup
-- Target: Databricks Unity Catalog
-- ════════════════════════════════════════════════════════════════

CREATE CATALOG IF NOT EXISTS healthcare_insurance;
USE CATALOG healthcare_insurance;

CREATE SCHEMA IF NOT EXISTS analytics
COMMENT 'Healthcare insurance analytics data for NLP-based Genie queries';

USE SCHEMA analytics;
