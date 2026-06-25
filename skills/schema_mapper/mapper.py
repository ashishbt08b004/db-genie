"""
Schema Mapper Skill.
Reads table metadata and auto-generates Genie Space instructions and sample questions.

Usage:
    from skills.schema_mapper import SchemaMapper

    mapper = SchemaMapper(host, token, catalog="my_catalog", schema="my_schema")
    instructions = mapper.generate_genie_instructions()
    questions = mapper.generate_sample_questions()
"""

import json
from typing import Optional
from dataclasses import dataclass, field

import httpx


@dataclass
class ColumnMetadata:
    name: str
    data_type: str
    comment: str = ""
    nullable: bool = True
    is_primary: bool = False


@dataclass
class TableMetadata:
    catalog: str
    schema: str
    name: str
    comment: str = ""
    columns: list[ColumnMetadata] = field(default_factory=list)

    @property
    def full_name(self) -> str:
        return f"{self.catalog}.{self.schema}.{self.name}"


class SchemaMapper:
    """
    Maps Unity Catalog schema metadata to Genie Space configuration.
    Can read live metadata from Databricks or from a local YAML schema.
    """

    def __init__(
        self,
        host: str = "",
        token: str = "",
        catalog: str = "default",
        schema: str = "default",
    ):
        self.host = host.rstrip("/")
        self.token = token
        self.catalog = catalog
        self.schema = schema
        self.tables: list[TableMetadata] = []
        self._client = None

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=30.0,
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json",
                },
            )
        return self._client

    # ─── Metadata Extraction ───

    def fetch_from_unity_catalog(self) -> list[TableMetadata]:
        """Fetch table and column metadata from Databricks Unity Catalog API."""
        # List tables
        resp = self.client.get(
            f"{self.host}/api/2.1/unity-catalog/tables",
            params={"catalog_name": self.catalog, "schema_name": self.schema},
        )
        resp.raise_for_status()
        tables_data = resp.json().get("tables", [])

        self.tables = []
        for t in tables_data:
            columns = []
            for col in t.get("columns", []):
                columns.append(ColumnMetadata(
                    name=col.get("name", ""),
                    data_type=col.get("type_text", col.get("type_name", "STRING")),
                    comment=col.get("comment", ""),
                    nullable=col.get("nullable", True),
                ))
            self.tables.append(TableMetadata(
                catalog=self.catalog,
                schema=self.schema,
                name=t.get("name", ""),
                comment=t.get("comment", ""),
                columns=columns,
            ))
        return self.tables

    def load_from_yaml(self, yaml_path: str) -> list[TableMetadata]:
        """Load table metadata from a YAML schema file (offline mode)."""
        import yaml
        with open(yaml_path, "r") as f:
            schema = yaml.safe_load(f)

        self.catalog = schema.get("catalog", self.catalog)
        self.schema = schema.get("schema", self.schema)
        self.tables = []

        for table_name, spec in schema.get("tables", {}).items():
            columns = []
            for col_name, col_spec in spec.get("columns", {}).items():
                columns.append(ColumnMetadata(
                    name=col_name,
                    data_type=col_spec.get("type", "STRING"),
                    comment=col_spec.get("description", ""),
                    nullable=col_spec.get("nullable_pct", 0) > 0,
                    is_primary=col_spec.get("primary_key", False),
                ))
            self.tables.append(TableMetadata(
                catalog=self.catalog,
                schema=self.schema,
                name=table_name,
                comment=spec.get("description", ""),
                columns=columns,
            ))
        return self.tables

    # ─── Genie Instructions Generation ───

    def generate_genie_instructions(self) -> str:
        """Generate Genie Space instruction text from table metadata."""
        lines = [
            f"# Data Dictionary: {self.catalog}.{self.schema}",
            "",
        ]

        for table in self.tables:
            lines.append(f"## {table.name}")
            if table.comment:
                lines.append(f"{table.comment}")
            lines.append("")

            if table.columns:
                lines.append("| Column | Type | Description |")
                lines.append("|--------|------|-------------|")
                for col in table.columns:
                    desc = col.comment or "(no description)"
                    pk = " (PK)" if col.is_primary else ""
                    lines.append(f"| {col.name}{pk} | {col.data_type} | {desc} |")
                lines.append("")

        # Add relationship hints
        relationships = self._detect_relationships()
        if relationships:
            lines.append("## Table Relationships")
            for rel in relationships:
                lines.append(f"- {rel}")
            lines.append("")

        return "\n".join(lines)

    def generate_sample_questions(self, n_per_table: int = 3) -> list[str]:
        """Generate sample NL questions based on schema structure."""
        questions = []

        for table in self.tables:
            numeric_cols = [c for c in table.columns if c.data_type.upper() in (
                "INT", "INTEGER", "BIGINT", "FLOAT", "DOUBLE", "DECIMAL", "LONG")]
            cat_cols = [c for c in table.columns if c.data_type.upper() in (
                "STRING", "VARCHAR") and not c.is_primary]
            date_cols = [c for c in table.columns if "DATE" in c.data_type.upper()
                         or "TIMESTAMP" in c.data_type.upper()]

            # Aggregation question
            if numeric_cols and cat_cols:
                num = numeric_cols[0].name
                cat = cat_cols[0].name
                questions.append(f"What is the average {num} by {cat} in {table.name}?")

            # Count question
            if cat_cols:
                cat = cat_cols[0].name
                questions.append(f"How many records are in {table.name} grouped by {cat}?")

            # Trend question
            if date_cols and numeric_cols:
                dt = date_cols[0].name
                num = numeric_cols[0].name
                questions.append(f"Show the monthly trend of {num} over {dt} in {table.name}")

            # Top-N question
            if numeric_cols:
                num = numeric_cols[0].name
                questions.append(f"What are the top 10 records by {num} in {table.name}?")

        return questions[:n_per_table * len(self.tables)]

    def generate_domain_glossary(self) -> dict[str, str]:
        """Extract domain terms from column names and comments."""
        glossary = {}
        for table in self.tables:
            if table.comment:
                # Use table name as term
                glossary[table.name] = table.comment
            for col in table.columns:
                if col.comment and len(col.comment) > 10:
                    glossary[col.name] = col.comment
        return glossary

    def _detect_relationships(self) -> list[str]:
        """Detect FK relationships by naming conventions."""
        relationships = []
        all_pks = {}
        for table in self.tables:
            for col in table.columns:
                if col.is_primary or col.name.endswith("_id") and col.name == f"{table.name[:-1]}_id":
                    all_pks[col.name] = table.name

        for table in self.tables:
            for col in table.columns:
                if col.name.endswith("_id") and not col.is_primary:
                    # Try to find matching PK table
                    base = col.name.replace("_id", "")
                    for pk_col, pk_table in all_pks.items():
                        if base in pk_table or pk_col == col.name:
                            relationships.append(
                                f"{table.name}.{col.name} -> {pk_table}.{pk_col}"
                            )
                            break
        return relationships

    def export_config(self, output_path: str):
        """Export the full Genie Space configuration as JSON."""
        config = {
            "catalog": self.catalog,
            "schema": self.schema,
            "instructions": self.generate_genie_instructions(),
            "sample_questions": self.generate_sample_questions(),
            "glossary": self.generate_domain_glossary(),
            "tables": [
                {
                    "name": t.name,
                    "full_name": t.full_name,
                    "comment": t.comment,
                    "columns": [
                        {"name": c.name, "type": c.data_type, "comment": c.comment}
                        for c in t.columns
                    ],
                }
                for t in self.tables
            ],
        }
        with open(output_path, "w") as f:
            json.dump(config, f, indent=2)
        print(f"Genie config exported to {output_path}")
