"""03 pipeline jobs: one row per post moving through the 30 agents."""

from datetime import datetime
from typing import Any

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import Base, Json, Timestamp, utcnow

SCHEMA_FILE = "03_content_pipeline"


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        Index("ix_jobs_workspace_status_created", "workspace_id", "status", "created_at"),
        {"info": {"schema_file": SCHEMA_FILE},
         "comment": "A post in the pipeline: its status, history, and the agents' shared state"},
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    topic: Mapped[str | None] = mapped_column(Text)
    platforms: Mapped[list[str]] = mapped_column(Json, default=list)
    # queued, running, waiting_for_agents, awaiting_approval, changes_requested,
    # approved, scheduled, publishing, published, rejected, failed
    status: Mapped[str] = mapped_column(String(32), default="queued")
    # Script, scene plan, media keys (never the files themselves), post ids...
    state: Mapped[dict[str, Any]] = mapped_column(Json, default=dict)
    history: Mapped[list[dict[str, Any]]] = mapped_column(Json, default=list)
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
