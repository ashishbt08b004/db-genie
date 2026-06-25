---
name: data-generator
description: Generate synthetic data for any domain from a YAML schema config. Use this skill whenever you need to create dummy/test data for a new dataset, populate tables with realistic fake data, or bootstrap a prototype with synthetic records. Triggers when users mention generating data, creating test datasets, synthetic data, dummy data, Faker, or populating tables for demos.
---

# Data Generator Skill

Generate realistic synthetic datasets from declarative YAML schema configs. Supports configurable row counts, foreign key relationships, weighted distributions, and domain-specific Faker methods.

## When to Use

- Bootstrapping a new analytics prototype with dummy data
- Creating test datasets for development or QA
- Populating Databricks/warehouse tables for demos
- Generating domain-specific data (healthcare, retail, finance, etc.)

## Quick Start

```python
from skills.data_generator import DataGenerator

gen = DataGenerator("config/schemas/my_domain.yaml")
gen.generate(output_dir="output/", scale=1.0)
```

## YAML Schema Format

```yaml
catalog: my_catalog
schema: my_schema
seed: 42
generation_order:        # optional: control FK dependency order
  - customers
  - orders

tables:
  customers:
    description: "Customer master data"
    rows: 10000
    columns:
      customer_id:
        type: string
        primary_key: true
        prefix: "CUST-"
      name:
        faker: name
      state:
        values: ["CA", "TX", "NY", "FL"]
        weights: [30, 25, 25, 20]
      signup_date:
        type: date
      credit_score:
        type: int
        range: [300, 850]

  orders:
    description: "Sales orders"
    rows: 100000
    columns:
      order_id:
        type: string
        primary_key: true
        prefix: "ORD-"
      customer_id:
        fk_table: customers
        fk_column: customer_id
      amount:
        type: float
        range: [5.00, 5000.00]
      status:
        values: ["completed", "pending", "cancelled"]
        weights: [70, 20, 10]
```

## Column Spec Options

| Field | Description |
|-------|-------------|
| `type` | `string`, `int`, `float`, `date`, `boolean` |
| `primary_key` | `true` — auto-generates sequential IDs |
| `prefix` | String prefix for PK values (e.g., `"ORD-"`) |
| `faker` | Any Faker method name (`name`, `email`, `city`, `phone_number`, etc.) |
| `values` | List of allowed values for random selection |
| `weights` | Probability weights for `values` list |
| `range` | `[min, max]` for numeric types |
| `nullable_pct` | Fraction of rows that should be null (0.0 to 1.0) |
| `fk_table` | Foreign key reference table name |
| `fk_column` | Foreign key reference column name |

## Scaling

Use `scale` to control dataset size without changing the YAML:

```python
gen.generate(scale=0.1)  # 10% of defined row counts (quick test)
gen.generate(scale=1.0)  # full dataset
gen.generate(scale=5.0)  # 5x for stress testing
```

## Inspecting Metadata

```python
info = gen.get_table_info()
for table in info:
    print(f"{table['table_name']}: {table['row_count']} rows, {len(table['columns'])} columns")
```
