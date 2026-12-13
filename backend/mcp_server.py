
import os
from datetime import date
from typing import Optional

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float
)
from sqlalchemy.orm import (
    sessionmaker,
    declarative_base
)

from mcp.server.fastmcp import FastMCP


# MCP server
mcp = FastMCP(
    "FollowUpHQ",
    stateless_http=True,
    json_response=True,
    host="0.0.0.0"
)


# Use the same database URL as FastAPI
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./followuphq.db"
)

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://",
        "postgresql+psycopg://",
        1
    )
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
else:
    engine = create_engine(DATABASE_URL)


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# Same leads table used by FastAPI
class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    company = Column(String, nullable=False)
    email = Column(String, nullable=False)
    value = Column(Float, default=0)
    status = Column(String, default="New")
    follow_up_date = Column(String, nullable=True)


def get_db():
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


def lead_to_dict(lead):
    return {
        "id": lead.id,
        "name": lead.name,
        "company": lead.company,
        "email": lead.email,
        "value": lead.value,
        "status": lead.status,
        "follow_up_date": lead.follow_up_date
    }


# 1. Create lead
@mcp.tool()
def create_lead(
    name: str,
    company: str,
    email: str,
    value: float = 0,
    status: str = "New",
    follow_up_date: Optional[str] = None
) -> dict:
    """Create a new customer lead in FollowUpHQ."""

    db = get_db()
    try:
        new_lead = Lead(
            name=name,
            company=company,
            email=email,
            value=value,
            status=status,
            follow_up_date=follow_up_date
        )

        db.add(new_lead)
        db.commit()
        db.refresh(new_lead)

        return lead_to_dict(new_lead)
    finally:
        db.close()


# 2. List leads
@mcp.tool()
def list_leads() -> list[dict]:
    """List all customer leads from FollowUpHQ."""

    db = get_db()
    try:
        leads = db.query(Lead).order_by(Lead.id.desc()).all()
        return [lead_to_dict(lead) for lead in leads]
    finally:
        db.close()


# 3. Update lead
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

    db = get_db()
    try:
        lead = db.query(Lead).filter(
            Lead.id == lead_id
        ).first()

        if not lead:
            return {"error": "Lead not found"}

        updates = {
            "name": name,
            "company": company,
            "email": email,
            "value": value,
            "status": status
        }

        for field, val in updates.items():
            if val is not None:
                setattr(lead, field, val)

        db.commit()
        db.refresh(lead)

        return lead_to_dict(lead)
    finally:
        db.close()


# 4. Schedule follow-up
@mcp.tool()
def schedule_followup(
    lead_id: int,
    follow_up_date: str
) -> dict:
    """Schedule a follow-up using YYYY-MM-DD format."""

    try:
        date.fromisoformat(follow_up_date)
    except ValueError:
        return {"error": "Use YYYY-MM-DD date format"}

    db = get_db()
    try:
        lead = db.query(Lead).filter(
            Lead.id == lead_id
        ).first()

        if not lead:
            return {"error": "Lead not found"}

        lead.follow_up_date = follow_up_date

        db.commit()
        db.refresh(lead)

        return lead_to_dict(lead)
    finally:
        db.close()


# 5. Delete lead
@mcp.tool()
def delete_lead(lead_id: int) -> dict:
    """Delete a customer lead from FollowUpHQ."""

    db = get_db()
    try:
        lead = db.query(Lead).filter(
            Lead.id == lead_id
        ).first()

        if not lead:
            return {"error": "Lead not found"}

        db.delete(lead)
        db.commit()

        return {
            "message": "Lead deleted successfully",
            "lead_id": lead_id
        }
    finally:
        db.close()


if __name__ == "__main__":
    mcp.run()
