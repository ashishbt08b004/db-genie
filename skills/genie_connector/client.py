"""
Genie Connector Skill.
Domain-agnostic Databricks Genie API client with retry, polling, and result parsing.

Usage:
    from skills.genie_connector import GenieConnector

    genie = GenieConnector(
        host="https://my-workspace.databricks.com",
        token="dapi_xxx",
        space_id="my-space-id",
    )
    result = genie.ask("What are the top 10 customers by revenue?")
    print(result.sql)
    print(result.data)
"""

import time
import json
import logging
from typing import Optional
from dataclasses import dataclass, field

import httpx
import pandas as pd

logger = logging.getLogger(__name__)

TERMINAL_STATUSES = {"COMPLETED", "FAILED", "QUERY_RESULT_EXPIRED", "CANCELLED"}


@dataclass
class GenieResult:
    """Structured result from a Genie Space query."""
    status: str
    sql: str = ""
    description: str = ""
    data: Optional[pd.DataFrame] = None
    row_count: int = 0
    conversation_id: str = ""
    message_id: str = ""
    error: str = ""
    columns: list = field(default_factory=list)
    text_summary: str = ""

    def to_dict(self) -> dict:
        """Serialize to dict (for JSON transport)."""
        return {
            "status": self.status,
            "sql": self.sql,
            "description": self.description,
            "row_count": self.row_count,
            "columns": self.columns,
            "data": self.data.to_dict(orient="records") if self.data is not None else [],
            "conversation_id": self.conversation_id,
            "message_id": self.message_id,
            "text_summary": self.text_summary,
            "error": self.error,
        }

    def to_markdown(self) -> str:
        """Format result as markdown for LLM consumption."""
        parts = []
        if self.description:
            parts.append(f"**Description:** {self.description}")
        if self.sql:
            parts.append(f"**SQL:**\n```sql\n{self.sql}\n```")
        if self.data is not None and not self.data.empty:
            parts.append(f"**Results** ({self.row_count} rows):\n{self.data.to_markdown(index=False)}")
        if self.text_summary:
            parts.append(f"**Summary:** {self.text_summary}")
        if self.error:
            parts.append(f"**Error:** {self.error}")
        return "\n\n".join(parts) if parts else "No results."


class GenieConnector:
    """
    Abstracted Databricks Genie Space API client.
    Handles conversation lifecycle, polling, and result extraction
    with multiple fallback strategies.
    """

    def __init__(
        self,
        host: str,
        token: str,
        space_id: str,
        poll_interval: float = 3.0,
        poll_timeout: float = 300.0,
        http_timeout: float = 60.0,
    ):
        self.base_url = f"{host.rstrip('/')}/api/2.0/genie/spaces/{space_id}"
        self.host = host.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        self.poll_interval = poll_interval
        self.poll_timeout = poll_timeout
        self.client = httpx.Client(timeout=http_timeout)

    # ─── Low-level API methods ───

    def start_conversation(self, question: str) -> dict:
        resp = self.client.post(
            f"{self.base_url}/start-conversation",
            headers=self.headers,
            json={"content": question},
        )
        resp.raise_for_status()
        return resp.json()

    def send_message(self, conversation_id: str, question: str) -> dict:
        resp = self.client.post(
            f"{self.base_url}/conversations/{conversation_id}/messages",
            headers=self.headers,
            json={"content": question},
        )
        resp.raise_for_status()
        return resp.json()

    def get_message(self, conversation_id: str, message_id: str) -> dict:
        resp = self.client.get(
            f"{self.base_url}/conversations/{conversation_id}/messages/{message_id}",
            headers=self.headers,
        )
        resp.raise_for_status()
        return resp.json()

    def get_query_result(self, conversation_id: str, message_id: str, attachment_id: str) -> dict:
        resp = self.client.get(
            f"{self.base_url}/conversations/{conversation_id}/messages/{message_id}/query-result/{attachment_id}",
            headers=self.headers,
        )
        resp.raise_for_status()
        return resp.json()

    def get_statement_result(self, statement_id: str) -> dict:
        resp = self.client.get(
            f"{self.host}/api/2.0/sql/statements/{statement_id}",
            headers=self.headers,
        )
        resp.raise_for_status()
        return resp.json()

    # ─── Polling ───

    def poll_until_complete(self, conversation_id: str, message_id: str) -> dict:
        elapsed = 0.0
        last_status = ""
        while elapsed < self.poll_timeout:
            result = self.get_message(conversation_id, message_id)
            status = result.get("status", "UNKNOWN")
            if status != last_status:
                logger.info(f"Genie status: {status} (elapsed: {elapsed:.0f}s)")
                last_status = status
            if status in TERMINAL_STATUSES:
                return result
            time.sleep(self.poll_interval)
            elapsed += self.poll_interval
        return {
            "status": "TIMEOUT",
            "error": f"Timed out after {int(self.poll_timeout)}s (last: {last_status}). Warehouse may be starting.",
        }

    # ─── Result Extraction ───

    def _extract_attachments(self, msg_result: dict) -> dict:
        """Parse SQL, description, IDs, and text summary from attachments."""
        sql = ""
        description = ""
        attachment_id = ""
        statement_id = ""
        text_summary = ""

        for att in msg_result.get("attachments", []):
            query_info = att.get("query", {})
            if query_info:
                sql = query_info.get("query", "") or query_info.get("sql", "")
                description = query_info.get("description", "")
                attachment_id = att.get("attachment_id", "")
                statement_id = query_info.get("statement_id", "")
            text_info = att.get("text", {})
            if text_info:
                text_summary = text_info.get("content", "") or text_info.get("value", "")

        if not statement_id:
            statement_id = msg_result.get("query_result", {}).get("statement_id", "")
        if not description and text_summary:
            description = text_summary

        return {
            "sql": sql,
            "description": description,
            "attachment_id": attachment_id,
            "statement_id": statement_id,
            "text_summary": text_summary,
        }

    def _fetch_data(self, conv_id: str, msg_id: str, attachment_id: str, statement_id: str) -> tuple:
        """Fetch query result data with fallback strategies. Returns (DataFrame, columns)."""
        df = None
        columns = []

        # Strategy 1: Genie query-result endpoint
        if attachment_id:
            try:
                qr = self.get_query_result(conv_id, msg_id, attachment_id)
                columns = [
                    col.get("name", f"col_{i}")
                    for i, col in enumerate(
                        qr.get("manifest", {}).get("schema", {}).get("columns", [])
                    )
                ]
                rows = (
                    qr.get("result", {}).get("data_array", [])
                    or qr.get("statement_result", {}).get("data_array", [])
                )
                if not columns:
                    for key in ("result", "statement_result"):
                        section = qr.get(key, {})
                        if section.get("columns"):
                            columns = [c.get("name", f"col_{i}") for i, c in enumerate(section["columns"])]
                            break
                if rows and columns:
                    df = pd.DataFrame(rows, columns=columns)
                elif rows:
                    df = pd.DataFrame(rows)
                    columns = list(df.columns)
            except Exception as e:
                logger.warning(f"Genie query-result failed: {e}")

        # Strategy 2: SQL Statement API fallback
        if df is None and statement_id:
            try:
                stmt = self.get_statement_result(statement_id)
                columns = [
                    col.get("name", f"col_{i}")
                    for i, col in enumerate(
                        stmt.get("manifest", {}).get("schema", {}).get("columns", [])
                    )
                ]
                rows = stmt.get("result", {}).get("data_array", [])
                if rows and columns:
                    df = pd.DataFrame(rows, columns=columns)
            except Exception as e:
                logger.warning(f"Statement API fallback failed: {e}")

        return df, columns

    # ─── Public Interface ───

    def ask(self, question: str, conversation_id: str = "") -> GenieResult:
        """
        Send a natural language question and get structured results.

        Args:
            question: Natural language analytics question.
            conversation_id: Optional existing conversation for follow-ups.

        Returns:
            GenieResult with sql, data, status, and metadata.
        """
        try:
            if conversation_id:
                resp = self.send_message(conversation_id, question)
                conv_id = conversation_id
            else:
                resp = self.start_conversation(question)
                conv_id = resp.get("conversation_id", "")

            msg_id = resp.get("message_id", "")
            msg_result = self.poll_until_complete(conv_id, msg_id)
            status = msg_result.get("status", "UNKNOWN")

            if status != "COMPLETED":
                return GenieResult(
                    status=status,
                    conversation_id=conv_id,
                    message_id=msg_id,
                    error=msg_result.get("error", f"Status: {status}"),
                )

            extracted = self._extract_attachments(msg_result)
            df, columns = self._fetch_data(
                conv_id, msg_id,
                extracted["attachment_id"],
                extracted["statement_id"],
            )

            return GenieResult(
                status="COMPLETED",
                sql=extracted["sql"],
                description=extracted["description"],
                data=df,
                row_count=len(df) if df is not None else 0,
                conversation_id=conv_id,
                message_id=msg_id,
                columns=columns,
                text_summary=extracted["text_summary"],
            )

        except httpx.HTTPStatusError as e:
            return GenieResult(status="ERROR", error=f"HTTP {e.response.status_code}: {e.response.text}")
        except Exception as e:
            return GenieResult(status="ERROR", error=str(e))
