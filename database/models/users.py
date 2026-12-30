"""01 users and workspaces. Each user belongs to one workspace (their brand)."""

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import Base, Timestamp, utcnow

SCHEMA_FILE = "01_users_workspaces"


class Workspace(Base):
    __tablename__ = "workspaces"
    __table_args__ = {"info": {"schema_file": SCHEMA_FILE}, "comment": "A brand or client; everything else belongs to one"}

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"info": {"schema_file": SCHEMA_FILE}, "comment": "People who log in"}

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(200))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
