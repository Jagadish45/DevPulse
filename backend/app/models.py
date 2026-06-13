# backend/app/models.py
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Enum, Text, Boolean
from sqlalchemy.orm import relationship
import enum
import datetime

from app.database import Base

class PRLabel(str, enum.Enum):
    bug = "bug"
    feature = "feature"
    chore = "chore"
    blocked = "blocked"
    unknown = "unknown"

class AgentState(str, enum.Enum):
    pending = "pending"
    triaging = "triaging"
    nudging = "nudging"
    resolved = "resolved"
    skipped = "skipped"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    github_id = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, nullable=False)
    avatar_url = Column(String)
    access_token = Column(String)  # GitHub OAuth token
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    pull_requests = relationship("PullRequest", back_populates="owner")

class PullRequest(Base):
    __tablename__ = "pull_requests"
    id = Column(Integer, primary_key=True, index=True)
    github_pr_id = Column(String, nullable=False)
    repo_full_name = Column(String, nullable=False, index=True)
    title = Column(String)
    body = Column(Text)
    author = Column(String)
    author_github_id = Column(String, ForeignKey("users.github_id"))
    url = Column(String)
    state = Column(String)          # open, closed, merged
    ci_status = Column(String)      # pending, success, failure, none
    ci_log_url = Column(String)     # raw log URL from GitHub Actions
    ci_log_summary = Column(Text)   # Claude-parsed 3-line summary
    label = Column(Enum(PRLabel), default=PRLabel.unknown)
    label_confidence = Column(String)
    is_stale = Column(Boolean, default=False)
    days_open = Column(Integer, default=0)
    agent_state = Column(Enum(AgentState), default=AgentState.pending)
    agent_summary = Column(Text)    # Triage agent output
    agent_ran_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    owner = relationship("User", back_populates="pull_requests")

class WebhookEvent(Base):
    __tablename__ = "webhook_events"
    # This table is the "SQS message log" — raw events before processing
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False)  # pull_request, check_run, etc.
    delivery_id = Column(String, unique=True)    # GitHub's X-GitHub-Delivery header
    payload = Column(Text, nullable=False)       # raw JSON string
    processed = Column(Boolean, default=False, index=True)
    processing_error = Column(Text)              # capture failures
    received_at = Column(DateTime, default=datetime.datetime.utcnow)
    processed_at = Column(DateTime)