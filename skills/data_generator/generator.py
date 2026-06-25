"""
Data Generator Skill.
Domain-agnostic synthetic data generation driven by YAML schema configs.

Usage:
    from skills.data_generator import DataGenerator

    gen = DataGenerator("config/schemas/my_domain.yaml")
    gen.generate(output_dir="output/", scale=1.0)
"""

import os
import csv
import random
import importlib
from datetime import date, timedelta
from typing import Any, Callable, Optional

import yaml
from faker import Faker

fake = Faker()


class ColumnSpec:
    """Specification for generating a single column."""

    def __init__(self, name: str, spec: dict):
        self.name = name
        self.type = spec.get("type", "string")
        self.faker_method = spec.get("faker", None)
        self.values = spec.get("values", None)
        self.weights = spec.get("weights", None)
        self.range = spec.get("range", None)
        self.format = spec.get("format", None)
        self.nullable_pct = spec.get("nullable_pct", 0.0)
        self.unique = spec.get("unique", False)
        self.fk_table = spec.get("fk_table", None)
        self.fk_column = spec.get("fk_column", None)
        self.prefix = spec.get("prefix", "")
        self.is_pk = spec.get("primary_key", False)

    def generate_value(self, row_index: int, context: dict) -> Any:
        """Generate a single value for this column."""
        # Nullable check
        if self.nullable_pct > 0 and random.random() < self.nullable_pct:
            return ""

        # Foreign key lookup
        if self.fk_table and self.fk_column:
            fk_data = context.get("tables", {}).get(self.fk_table, [])
            if fk_data:
                row = random.choice(fk_data)
                col_idx = context.get("headers", {}).get(self.fk_table, []).index(self.fk_column)
                return row[col_idx]
            return ""

        # Primary key with prefix
        if self.is_pk:
            return f"{self.prefix}{row_index + 1:07d}"

        # Weighted choice from values list
        if self.values:
            if self.weights:
                return random.choices(self.values, weights=self.weights, k=1)[0]
            return random.choice(self.values)

        # Numeric range
        if self.range and self.type in ("int", "integer"):
            return random.randint(self.range[0], self.range[1])
        if self.range and self.type in ("float", "double", "decimal"):
            return round(random.uniform(self.range[0], self.range[1]), 2)

        # Faker method
        if self.faker_method:
            method = getattr(fake, self.faker_method, None)
            if method:
                val = method()
                if isinstance(val, date):
                    return val.isoformat()
                return val

        # Type-based defaults
        if self.type == "date":
            start = date(2021, 1, 1)
            end = date(2025, 12, 31)
            delta = (end - start).days
            return (start + timedelta(days=random.randint(0, delta))).isoformat()
        if self.type in ("int", "integer"):
            return random.randint(1, 1000)
        if self.type in ("float", "double", "decimal"):
            return round(random.uniform(0.01, 10000.0), 2)
        if self.type == "boolean":
            return random.choice([0, 1])

        # Default: random string via faker
        return fake.word()


class TableGenerator:
    """Generates data for a single table based on its YAML spec."""

    def __init__(self, name: str, spec: dict):
        self.name = name
        self.description = spec.get("description", "")
        self.base_rows = spec.get("rows", 1000)
        self.columns = [
            ColumnSpec(col_name, col_spec)
            for col_name, col_spec in spec.get("columns", {}).items()
        ]
        self.custom_generator = spec.get("custom_generator", None)

    @property
    def headers(self) -> list[str]:
        return [col.name for col in self.columns]

    def generate(self, scale: float, context: dict) -> list[list]:
        """Generate all rows for this table."""
        n_rows = max(1, int(self.base_rows * scale))
        rows = []
        for i in range(n_rows):
            row = [col.generate_value(i, context) for col in self.columns]
            rows.append(row)
        return rows


class DataGenerator:
    """
    Domain-agnostic data generator driven by YAML schema configs.

    YAML schema format:
        catalog: my_catalog
        schema: my_schema
        seed: 42
        tables:
          table_name:
            description: "What this table contains"
            rows: 10000
            columns:
              id:
                type: string
                primary_key: true
                prefix: "TBL-"
              name:
                faker: name
              category:
                values: ["A", "B", "C"]
                weights: [50, 30, 20]
              amount:
                type: float
                range: [10.0, 5000.0]
              ref_id:
                fk_table: other_table
                fk_column: id
              created_date:
                type: date
    """

    def __init__(self, schema_path: str):
        with open(schema_path, "r") as f:
            self.schema = yaml.safe_load(f)

        self.catalog = self.schema.get("catalog", "default")
        self.schema_name = self.schema.get("schema", "default")
        self.seed = self.schema.get("seed", 42)
        self.generation_order = self.schema.get("generation_order", [])

        # Parse table specs
        self.table_generators: dict[str, TableGenerator] = {}
        for table_name, table_spec in self.schema.get("tables", {}).items():
            if "columns" in table_spec:
                self.table_generators[table_name] = TableGenerator(table_name, table_spec)

    def _resolve_order(self) -> list[str]:
        """Determine table generation order respecting FK dependencies."""
        if self.generation_order:
            return self.generation_order

        # Simple: tables without FK deps first, then the rest
        no_deps = []
        has_deps = []
        for name, gen in self.table_generators.items():
            has_fk = any(col.fk_table for col in gen.columns)
            if has_fk:
                has_deps.append(name)
            else:
                no_deps.append(name)
        return no_deps + has_deps

    def generate(
        self,
        output_dir: str = "output",
        scale: float = 1.0,
        format: str = "csv",
    ) -> dict[str, int]:
        """
        Generate all tables and write to output directory.

        Args:
            output_dir: Directory to write output files.
            scale: Multiplier for row counts (0.1 = 10%, 1.0 = full).
            format: Output format ("csv").

        Returns:
            Dict mapping table name to row count generated.
        """
        os.makedirs(output_dir, exist_ok=True)
        Faker.seed(self.seed)
        random.seed(self.seed)

        context = {"tables": {}, "headers": {}}
        results = {}
        order = self._resolve_order()

        print(f"Generating {len(order)} tables (scale={scale}x)")
        print(f"Catalog: {self.catalog}.{self.schema_name}")
        print()

        for i, table_name in enumerate(order):
            gen = self.table_generators.get(table_name)
            if not gen:
                continue

            n_target = max(1, int(gen.base_rows * scale))
            print(f"[{i+1}/{len(order)}] {table_name} ({n_target:,} rows)...")

            rows = gen.generate(scale, context)

            # Store for FK lookups by subsequent tables
            context["tables"][table_name] = rows
            context["headers"][table_name] = gen.headers

            # Write output
            filepath = os.path.join(output_dir, f"{table_name}.csv")
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(gen.headers)
                writer.writerows(rows)

            results[table_name] = len(rows)
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            print(f"  -> {filepath} ({len(rows):,} rows, {size_mb:.1f} MB)")

        print(f"\nGeneration complete: {sum(results.values()):,} total rows")
        return results

    def get_table_info(self) -> list[dict]:
        """Return metadata about all tables for documentation/mapping."""
        info = []
        for name, gen in self.table_generators.items():
            info.append({
                "table_name": name,
                "description": gen.description,
                "row_count": gen.base_rows,
                "columns": [
                    {
                        "name": col.name,
                        "type": col.type,
                        "primary_key": col.is_pk,
                        "fk_table": col.fk_table,
                        "fk_column": col.fk_column,
                        "nullable": col.nullable_pct > 0,
                    }
                    for col in gen.columns
                ],
            })
        return info
