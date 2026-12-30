"""07 post metrics: views, likes and comments pulled at 1h, 24h and 7d after posting."""

from datetime import datetime
from typing import Any

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import Base, BigId, Json, Timestamp, utcnow


class PostMetric(Base):
    __tablename__ = "post_metrics"
    __table_args__ = (
        Index("ix_post_metrics_workspace_platform", "workspace_id", "platform"),
        {"info": {"schema_file": "07_analytics"}, "comment": "One metrics reading for one published post"},
    )

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    job_id: Mapped[str | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    platform: Mapped[str] = mapped_column(String(32))
    post_id: Mapped[str] = mapped_column(String(200))
    posted_at: Mapped[datetime | None] = mapped_column(Timestamp)
    metrics: Mapped[dict[str, Any]] = mapped_column(Json, default=dict)
    pulled_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
