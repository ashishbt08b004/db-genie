---
name: schema-mapper
description: Map dataset schemas to Databricks Genie Space configurations. Use this skill whenever you need to auto-generate Genie instructions, sample questions, or data dictionaries from Unity Catalog or YAML metadata. Triggers when users mention configuring Genie, setting up a Genie Space for a new dataset, generating sample questions, creating a data dictionary, or mapping table schemas.
---

# Schema Mapper Skill

Reads table metadata from Databricks Unity Catalog or YAML schema files and auto-generates Genie Space instructions, sample NL questions, and domain glossaries.

## When to Use

- Setting up a new Databricks Genie Space for a dataset
- Generating a data dictionary from existing tables
- Creating sample questions to train Genie on a new domain
- Documenting table relationships and column descriptions

## Quick Start

### From Unity Catalog (live)

```python
from skills.schema_mapper import SchemaMapper

mapper = SchemaMapper(
    host="https://my-workspace.databricks.com",
    token="dapi_xxx",
    catalog="my_catalog",
    schema="my_schema",
)
mapper.fetch_from_unity_catalog()
```

### From YAML (offline)

```python
mapper = SchemaMapper()
mapper.load_from_yaml("config/schemas/my_domain.yaml")
```

## Generating Genie Configuration

### Instructions (Markdown data dictionary)

```python
instructions = mapper.generate_genie_instructions()
print(instructions)
```

Output:
```markdown
# Data Dictionary: my_catalog.my_schema

## customers
Customer master data

| Column | Type | Description |
|--------|------|-------------|
| customer_id (PK) | STRING | Unique customer identifier |
| name | STRING | Full customer name |
...

## Table Relationships
- orders.customer_id -> customers.customer_id
```

### Sample Questions

```python
questions = mapper.generate_sample_questions(n_per_table=3)
for q in questions:
    print(f"  - {q}")
```

Auto-generates questions based on column types:
- Numeric columns → aggregation questions ("What is the average X by Y?")
- Categorical columns → count/grouping questions
- Date columns → trend questions ("Show monthly trend of X")
- High-cardinality columns → top-N questions

### Domain Glossary

```python
glossary = mapper.generate_domain_glossary()
# {"customer_id": "Unique customer identifier", ...}
```

Extracts terms from table/column comments for Genie domain instructions.

## Full Export

Export everything as a single JSON config file:

```python
mapper.export_config("genie_config.json")
```

This produces a JSON file with `instructions`, `sample_questions`, `glossary`, and full table/column metadata — ready to paste into a Genie Space setup.
