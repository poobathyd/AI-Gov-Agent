from sqlalchemy import Column, Integer, String, Text, Float, JSON, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from database import Base


class Module(Base):
    __tablename__ = "modules"
    id = Column(String(5), primary_key=True)          # M1..M10, H1..H10, ...
    sector = Column(String(20), nullable=False, default="Education")  # Education | Healthcare | ...
    name = Column(String(120), nullable=False)
    standards = Column(Text)
    focus = Column(Text)
    base_weight = Column(Float, nullable=False)


class Question(Base):
    __tablename__ = "questions"
    qid = Column(String(12), primary_key=True)        # e.g. DG-2, H-MD-1
    sector = Column(String(20), nullable=False, default="Education")  # Education | Healthcare | ...
    module_id = Column(String(5), ForeignKey("modules.id"), nullable=False)
    qtype = Column(String(10), nullable=False)        # Gate | Maturity
    text = Column(Text, nullable=False)
    reference = Column(Text)                          # clause & source reference
    evidence = Column(Text)
    applies_to = Column(String(80))                   # applicability tag
    focus_areas = Column(String(120))
    weight = Column(Integer, default=2)
    source_url = Column(Text)                          # primary source link (first of sources; kept for compatibility)
    sources = Column(JSON)                             # [{label, url}] one official link per referenced framework
    reviewed_on = Column(String(10))                   # ISO date this control was last reviewed
    iso42001 = Column(String(60))                      # ISO/IEC 42001 clause / Annex A citation (numbers only)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(200), unique=True, nullable=False, index=True)
    full_name = Column(String(200), nullable=False)
    password_hash = Column(String(200), nullable=False)   # PBKDF2-SHA256, salted
    created_at = Column(DateTime, server_default=func.now())


class Assessment(Base):
    __tablename__ = "assessments"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    institution_name = Column(String(200), nullable=False)
    profile = Column(JSON, nullable=False)            # profiling answers
    created_at = Column(DateTime, server_default=func.now())


class Response(Base):
    __tablename__ = "responses"
    __table_args__ = (
        UniqueConstraint("assessment_id", "qid", name="uq_response_assessment_qid"),
    )
    id = Column(Integer, primary_key=True, autoincrement=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    qid = Column(String(12), ForeignKey("questions.qid"), nullable=False)
    score = Column(Integer)                           # 0-4 for Maturity items
    gate_result = Column(String(5))                   # Pass | Fail | NA for Gate items
    comment = Column(Text)                            # written rationale; required for Gate NA
    evidence_path = Column(String(300))               # relative path under backend/uploads/
    evidence_name = Column(String(200))               # original filename
    answered_at = Column(DateTime(timezone=True))     # last upsert, timezone-aware UTC


class Lead(Base):
    __tablename__ = "leads"
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(200), nullable=False, index=True)
    url = Column(String(300))
    domain = Column(String(200))
    sector = Column(String(20))
    jurisdiction = Column(String(20))
    score = Column(Integer)
    risk = Column(String(10))
    created_at = Column(DateTime, server_default=func.now())


class Unsubscribe(Base):
    __tablename__ = "unsubscribes"
    email = Column(String(200), primary_key=True)
    created_at = Column(DateTime, server_default=func.now())


class AgentChatMessage(Base):
    __tablename__ = "agent_chat_messages"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(String(50), nullable=False, index=True)
    role = Column(String(10), nullable=False)
    content = Column(Text, nullable=False)
    sector = Column(String(20))
    sources_json = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())


class AgentSuggestion(Base):
    __tablename__ = "agent_suggestions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    qid = Column(String(12), ForeignKey("questions.qid"), nullable=False)
    suggested_score = Column(Integer)
    suggested_gate = Column(String(5))
    reasoning = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
