import secrets
from fastapi.responses import JSONResponse
from datetime import date
from contextlib import asynccontextmanager
from mcp_server import mcp
from typing import Optional
import os

from pydantic import BaseModel, ConfigDict
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float
)
from sqlalchemy.orm import (
    sessionmaker,
    declarative_base,
    Session
)


# Initialize FastAPI
@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="FollowUpHQ API",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# Protect MCP endpoint with API key

@app.middleware("http")
async def protect_mcp(request, call_next):
    if request.url.path.startswith("/mcp"):
        expected_key = os.getenv("MCP_API_KEY", "")
        provided_key = request.headers.get("x-api-key", "")

        matches = (
            bool(expected_key)
            and secrets.compare_digest(
                provided_key.strip(),
                expected_key.strip()
            )
        )

        print(
            f"MCP AUTH CHECK: expected_length={len(expected_key)}, "
            f"provided_length={len(provided_key)}, match={matches}"
        )

        if not matches:
            return JSONResponse(
                status_code=401,
                content={"detail": "Unauthorized"}
            )

    return await call_next(request)



mcp_app = mcp.streamable_http_app()
app.mount("/mcp", mcp_app)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://followuphq-steel.vercel.app",
    "http://localhost:6274",
    "http://127.0.0.1:6274"
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Database configuration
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


# Lead database model
class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    company = Column(String, nullable=False)
    email = Column(String, nullable=False)
    value = Column(Float, default=0)
    status = Column(String, default="New")
    follow_up_date = Column(String, nullable=True)


# Create database tables
Base.metadata.create_all(bind=engine)


# Database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Response model
class LeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    company: str
    email: str
    value: float
    status: str
    follow_up_date: Optional[str] = None


# Request models
class LeadCreate(BaseModel):
    name: str
    company: str
    email: str
    value: float = 0
    status: str = "New"
    follow_up_date: Optional[str] = None


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    email: Optional[str] = None
    value: Optional[float] = None
    status: Optional[str] = None
    follow_up_date: Optional[str] = None


class FollowUpRequest(BaseModel):
    follow_up_date: date


# Home route
@app.get("/")
def home():
    return {"message": "FollowUpHQ Backend is running!"}


# Get all leads
@app.get("/leads", response_model=list[LeadResponse])
def get_leads(db: Session = Depends(get_db)):
    return db.query(Lead).order_by(Lead.id.desc()).all()


# Get one lead
@app.get("/leads/{lead_id}", response_model=LeadResponse)
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return lead


# Create a new lead
@app.post("/leads", response_model=LeadResponse)
def create_lead(lead: LeadCreate, db: Session = Depends(get_db)):
    new_lead = Lead(
        name=lead.name,
        company=lead.company,
        email=lead.email,
        value=lead.value,
        status=lead.status,
        follow_up_date=lead.follow_up_date
    )

    db.add(new_lead)
    db.commit()
    db.refresh(new_lead)

    return new_lead


# Update lead details or status
@app.patch("/leads/{lead_id}", response_model=LeadResponse)
def update_lead(
    lead_id: int,
    lead_data: LeadUpdate,
    db: Session = Depends(get_db)
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    updates = lead_data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(lead, field, value)

    db.commit()
    db.refresh(lead)

    return lead


# Schedule or change a follow-up
@app.post("/leads/{lead_id}/follow-up", response_model=LeadResponse)
def schedule_followup(
    lead_id: int,
    followup: FollowUpRequest,
    db: Session = Depends(get_db)
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    lead.follow_up_date = followup.follow_up_date.isoformat()

    db.commit()
    db.refresh(lead)

    return lead


# Get all scheduled follow-ups
@app.get("/follow-ups", response_model=list[LeadResponse])
def get_follow_ups(db: Session = Depends(get_db)):
    return (
        db.query(Lead)
        .filter(Lead.follow_up_date.isnot(None))
        .order_by(Lead.follow_up_date.asc())
        .all()
    )


# Delete a lead
@app.delete("/leads/{lead_id}")
def delete_lead(
    lead_id: int,
    db: Session = Depends(get_db)
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    db.delete(lead)
    db.commit()

    return {"message": "Lead deleted successfully"}
