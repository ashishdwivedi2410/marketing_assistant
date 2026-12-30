"""06 research snapshots: what the Researcher and Competitor teams found, kept over time."""

from datetime import datetime
from typing import Any

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import Base, BigId, Json, Timestamp, utcnow


class ResearchSnapshot(Base):
    __tablename__ = "research_snapshots"
    __table_args__ = (
        Index("ix_research_workspace_kind_taken", "workspace_id", "kind", "taken_at"),
        {"info": {"schema_file": "06_research"},
         "comment": "Trends, keywords and competitor findings from each pipeline run"},
    )

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    job_id: Mapped[str | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    kind: Mapped[str] = mapped_column(String(64))  # the state key, e.g. trend_candidates, competitor_posts
    data: Mapped[Any] = mapped_column(Json)
    taken_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
