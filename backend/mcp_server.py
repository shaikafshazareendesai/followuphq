
import sqlite3
from pathlib import Path
from datetime import date
from typing import Optional

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "FollowUpHQ",
    stateless_http=True,
    json_response=True,
    host="0.0.0.0"
)

# Use the same database as the FastAPI backend
DB_PATH = Path(__file__).with_name("followuphq.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@mcp.tool()
def create_lead(
    name: str,
    company: str,
    email: str,
    value: float = 0,
    status: str = "New"
) -> dict:
    """Create a new customer lead in FollowUpHQ."""
    with get_connection() as conn:
        cursor = conn.execute(
            """INSERT INTO leads
            (name, company, email, value, status)
            VALUES (?, ?, ?, ?, ?)""",
            (name, company, email, value, status)
        )
        lead_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM leads WHERE id = ?", (lead_id,)
        ).fetchone()

    return dict(row)


@mcp.tool()
def list_leads() -> list[dict]:
    """List all customer leads from FollowUpHQ."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM leads ORDER BY id DESC"
        ).fetchall()

    return [dict(row) for row in rows]


@mcp.tool()
def update_lead(
    lead_id: int,
    name: Optional[str] = None,
    company: Optional[str] = None,
    email: Optional[str] = None,
    value: Optional[float] = None,
    status: Optional[str] = None
) -> dict:
    """Update the details or status of an existing lead."""
    updates = {
        "name": name,
        "company": company,
        "email": email,
        "value": value,
        "status": status
    }

    updates = {
        key: val for key, val in updates.items()
        if val is not None
    }

    if not updates:
        return {"message": "No changes provided"}

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM leads WHERE id = ?", (lead_id,)
        ).fetchone()

        if not existing:
            return {"error": "Lead not found"}

        set_clause = ", ".join(
            f"{key} = ?" for key in updates
        )

        conn.execute(
            f"UPDATE leads SET {set_clause} WHERE id = ?",
            (*updates.values(), lead_id)
        )

        row = conn.execute(
            "SELECT * FROM leads WHERE id = ?", (lead_id,)
        ).fetchone()

    return dict(row)


@mcp.tool()
def schedule_followup(
    lead_id: int,
    follow_up_date: str
) -> dict:
    """Schedule a follow-up for a lead using YYYY-MM-DD format."""
    try:
        date.fromisoformat(follow_up_date)
    except ValueError:
        return {"error": "Use the YYYY-MM-DD date format"}

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM leads WHERE id = ?", (lead_id,)
        ).fetchone()

        if not existing:
            return {"error": "Lead not found"}

        conn.execute(
            "UPDATE leads SET follow_up_date = ? WHERE id = ?",
            (follow_up_date, lead_id)
        )

        row = conn.execute(
            "SELECT * FROM leads WHERE id = ?", (lead_id,)
        ).fetchone()

    return dict(row)


@mcp.tool()
def delete_lead(lead_id: int) -> dict:
    """Delete a customer lead from FollowUpHQ."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM leads WHERE id = ?", (lead_id,)
        )

        if cursor.rowcount == 0:
            return {"error": "Lead not found"}

    return {
        "message": "Lead deleted successfully",
        "lead_id": lead_id
    }


if __name__ == "__main__":
    mcp.run()
