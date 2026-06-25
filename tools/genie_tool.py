"""
Databricks Genie Space API Tool.
Sends natural language questions, polls for results, returns SQL + data.
"""

import time
import json
import logging
import httpx
import pandas as pd
from typing import Optional
from dataclasses import dataclass, field
from langchain_core.tools import tool

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

from config.settings import (
    DATABRICKS_HOST,
    DATABRICKS_TOKEN,
    GENIE_SPACE_ID,
    GENIE_POLL_INTERVAL_SECONDS,
    GENIE_POLL_TIMEOUT_SECONDS,
)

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

    def to_summary(self) -> str:
        """Return a text summary suitable for LLM consumption."""
        if self.error:
            return f"Error: {self.error}"
        parts = []
        if self.description:
            parts.append(f"Description: {self.description}")
        if self.sql:
            parts.append(f"SQL:\n```sql\n{self.sql}\n```")
        if self.data is not None and not self.data.empty:
            parts.append(f"Results ({self.row_count} rows):\n{self.data.to_markdown(index=False)}")
        return "\n\n".join(parts) if parts else "No results returned."


class GenieClient:
    """Low-level client for Databricks Genie Space REST API."""

    def __init__(
        self,
        host: str = DATABRICKS_HOST,
        token: str = DATABRICKS_TOKEN,
        space_id: str = GENIE_SPACE_ID,
    ):
        self.base_url = f"{host.rstrip('/')}/api/2.0/genie/spaces/{space_id}"
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        self.client = httpx.Client(timeout=60.0)

    def start_conversation(self, question: str) -> dict:
        """Start a new Genie conversation with an initial question."""
        resp = self.client.post(
            f"{self.base_url}/start-conversation",
            headers=self.headers,
            json={"content": question},
        )
        resp.raise_for_status()
        return resp.json()

    def send_message(self, conversation_id: str, question: str) -> dict:
        """Send a follow-up message in an existing conversation."""
        resp = self.client.post(
            f"{self.base_url}/conversations/{conversation_id}/messages",
            headers=self.headers,
            json={"content": question},
        )
        resp.raise_for_status()
        return resp.json()

    def get_message(self, conversation_id: str, message_id: str) -> dict:
        """Poll message status and results."""
        resp = self.client.get(
            f"{self.base_url}/conversations/{conversation_id}/messages/{message_id}",
            headers=self.headers,
        )
        resp.raise_for_status()
        return resp.json()

    def get_query_result(
        self, conversation_id: str, message_id: str, attachment_id: str
    ) -> dict:
        """Retrieve the actual query result rows via Genie endpoint."""
        resp = self.client.get(
            f"{self.base_url}/conversations/{conversation_id}/messages/{message_id}/query-result/{attachment_id}",
            headers=self.headers,
        )
        resp.raise_for_status()
        return resp.json()

    def get_statement_result(self, statement_id: str) -> dict:
        """Retrieve query results via SQL Statement API as fallback."""
        host = self.base_url.split("/api/")[0]
        resp = self.client.get(
            f"{host}/api/2.0/sql/statements/{statement_id}",
            headers=self.headers,
        )
        resp.raise_for_status()
        return resp.json()

    def poll_until_complete(
        self, conversation_id: str, message_id: str
    ) -> dict:
        """Poll a message until it reaches a terminal status."""
        elapsed = 0.0
        last_status = ""
        while elapsed < GENIE_POLL_TIMEOUT_SECONDS:
            result = self.get_message(conversation_id, message_id)
            status = result.get("status", "UNKNOWN")
            if status != last_status:
                logger.info(f"Genie status: {status} (elapsed: {elapsed:.0f}s)")
                last_status = status
            if status in TERMINAL_STATUSES:
                return result
            time.sleep(GENIE_POLL_INTERVAL_SECONDS)
            elapsed += GENIE_POLL_INTERVAL_SECONDS
        logger.error(f"Genie poll timed out after {elapsed:.0f}s. Last status: {last_status}")
        return {"status": "TIMEOUT", "error": f"Genie query timed out after {int(GENIE_POLL_TIMEOUT_SECONDS)}s (last status: {last_status}). Your SQL warehouse may be starting up — try again in a minute."}

    def ask(self, question: str, conversation_id: str = "") -> GenieResult:
        """
        Full lifecycle: send question -> poll -> fetch results.
        Optionally continue an existing conversation.
        """
        try:
            # Start or continue conversation
            if conversation_id:
                resp = self.send_message(conversation_id, question)
                conv_id = conversation_id
            else:
                resp = self.start_conversation(question)
                conv_id = resp.get("conversation_id", "")

            msg_id = resp.get("message_id", "")

            # Poll until complete
            msg_result = self.poll_until_complete(conv_id, msg_id)
            status = msg_result.get("status", "UNKNOWN")

            logger.debug(f"Genie raw response keys: {list(msg_result.keys())}")
            logger.debug(f"Genie raw response: {json.dumps(msg_result, indent=2, default=str)[:3000]}")

            if status != "COMPLETED":
                return GenieResult(
                    status=status,
                    conversation_id=conv_id,
                    message_id=msg_id,
                    error=msg_result.get("error", f"Query ended with status: {status}"),
                )

            # Extract SQL, description, and IDs from attachments
            sql = ""
            description = ""
            attachment_id = ""
            statement_id = ""
            text_summary = ""
            attachments = msg_result.get("attachments", [])
            logger.debug(f"Attachments count: {len(attachments)}")
            for i, att in enumerate(attachments):
                logger.debug(f"Attachment {i} keys: {list(att.keys())}")
                query_info = att.get("query", {})
                if query_info:
                    sql = query_info.get("query", "") or query_info.get("sql", "")
                    description = query_info.get("description", "")
                    attachment_id = att.get("attachment_id", "")
                    statement_id = query_info.get("statement_id", "")
                    logger.debug(f"Found query attachment: sql={sql[:100]}..., statement_id={statement_id}")
                text_info = att.get("text", {})
                if text_info:
                    text_summary = text_info.get("content", "") or text_info.get("value", "")

            # Also check top-level query_result for statement_id
            if not statement_id:
                statement_id = msg_result.get("query_result", {}).get("statement_id", "")

            if text_summary and not description:
                description = text_summary

            logger.debug(f"Extracted SQL: {sql[:200] if sql else 'NONE'}")
            logger.debug(f"Extracted attachment_id: {attachment_id or 'NONE'}")
            logger.debug(f"Extracted statement_id: {statement_id or 'NONE'}")

            # Fetch query result data
            df = None
            row_count = 0
            columns = []

            # Strategy 1: Genie query-result endpoint
            if attachment_id:
                try:
                    qr = self.get_query_result(conv_id, msg_id, attachment_id)
                    logger.debug(f"Query result keys: {list(qr.keys())}")
                    logger.debug(f"Query result preview: {json.dumps(qr, indent=2, default=str)[:2000]}")

                    # Genie nests the SQL Statement API payload under "statement_response".
                    sr = qr.get("statement_response", qr)

                    # Extract columns from manifest or result
                    manifest = sr.get("manifest", {})
                    schema_info = manifest.get("schema", {})
                    columns = [
                        col.get("name", f"col_{i}")
                        for i, col in enumerate(schema_info.get("columns", []))
                    ]

                    # Extract rows from multiple possible paths
                    rows_data = (
                        sr.get("result", {}).get("data_array", [])
                        or sr.get("statement_result", {}).get("data_array", [])
                    )
                    if not rows_data and isinstance(sr.get("data"), dict):
                        rows_data = sr["data"].get("data_array", [])

                    # Fallback column extraction
                    if not columns:
                        for key in ["result", "statement_result"]:
                            section = sr.get(key, {})
                            if section.get("columns"):
                                columns = [c.get("name", f"col_{i}") for i, c in enumerate(section["columns"])]
                                break
                        if not columns and sr.get("columns"):
                            columns = [c.get("name", f"col_{i}") for i, c in enumerate(sr["columns"])]

                    logger.debug(f"Strategy 1 - Columns: {columns}, Rows: {len(rows_data)}")
                    if rows_data:
                        logger.debug(f"First row: {rows_data[0]}")

                    if rows_data and columns:
                        df = pd.DataFrame(rows_data, columns=columns)
                        row_count = len(df)
                except Exception as e:
                    logger.warning(f"Genie query-result endpoint failed: {e}")

            # Strategy 2: SQL Statement API via statement_id
            if df is None and statement_id:
                try:
                    logger.debug(f"Falling back to SQL Statement API: {statement_id}")
                    stmt = self.get_statement_result(statement_id)
                    logger.debug(f"Statement API keys: {list(stmt.keys())}")
                    logger.debug(f"Statement API preview: {json.dumps(stmt, indent=2, default=str)[:2000]}")

                    # Extract columns
                    stmt_manifest = stmt.get("manifest", {})
                    stmt_schema = stmt_manifest.get("schema", {})
                    columns = [
                        col.get("name", f"col_{i}")
                        for i, col in enumerate(stmt_schema.get("columns", []))
                    ]

                    # Extract rows
                    rows_data = stmt.get("result", {}).get("data_array", [])

                    logger.debug(f"Strategy 2 - Columns: {columns}, Rows: {len(rows_data)}")
                    if rows_data:
                        logger.debug(f"First row: {rows_data[0]}")

                    if rows_data and columns:
                        df = pd.DataFrame(rows_data, columns=columns)
                        row_count = len(df)
                except Exception as e:
                    logger.warning(f"Statement API fallback failed: {e}")

            # Use text summary from Genie if we have no other description
            if text_summary and not description:
                description = text_summary

            return GenieResult(
                status="COMPLETED",
                sql=sql,
                description=description,
                data=df,
                row_count=row_count,
                conversation_id=conv_id,
                message_id=msg_id,
                columns=columns,
            )

        except httpx.HTTPStatusError as e:
            return GenieResult(
                status="ERROR",
                error=f"HTTP {e.response.status_code}: {e.response.text}",
            )
        except Exception as e:
            return GenieResult(status="ERROR", error=str(e))


# Singleton client instance
_genie_client: Optional[GenieClient] = None


def get_genie_client() -> GenieClient:
    global _genie_client
    if _genie_client is None:
        _genie_client = GenieClient()
    return _genie_client


@tool(parse_docstring=True)
def databricks_genie_query(
    question: str, conversation_id: str = ""
) -> str:
    """Query healthcare insurance data using natural language via Databricks Genie.

    Sends a natural language question to the Databricks Genie Space which translates
    it to SQL, executes against the healthcare_insurance.analytics tables, and returns
    the results. Use this for any data question about claims, members, providers,
    pharmacy, authorizations, premiums, risk scores, or grievances.

    Args:
        question: Natural language analytics question about healthcare insurance data.
        conversation_id: Optional existing conversation ID for follow-up questions.
    """
    client = get_genie_client()
    result = client.ask(question, conversation_id)
    return json.dumps({
        "status": result.status,
        "sql": result.sql,
        "description": result.description,
        "row_count": result.row_count,
        "columns": result.columns,
        "data": result.data.to_dict(orient="records") if result.data is not None else [],
        "conversation_id": result.conversation_id,
        "error": result.error,
    }, default=str)
