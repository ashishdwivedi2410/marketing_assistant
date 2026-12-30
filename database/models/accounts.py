"""02 connected social accounts, login states, and incoming webhooks."""

from datetime import datetime
from typing import Any

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import Base, BigId, Json, Timestamp, utcnow

SCHEMA_FILE = "02_social_accounts"


class ConnectedAccount(Base):
    __tablename__ = "connected_accounts"
    __table_args__ = {"info": {"schema_file": SCHEMA_FILE},
                      "comment": "A workspace's login or keys for one integration (encrypted by the backend)"}

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True)
    integration: Mapped[str] = mapped_column(String(64), primary_key=True)  # e.g. social.youtube
    secret: Mapped[str] = mapped_column(Text)  # Fernet-encrypted token or credentials, never plain text
    account_name: Mapped[str | None] = mapped_column(String(200))
    connected_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)


class OAuthState(Base):
    __tablename__ = "oauth_states"
    __table_args__ = {"info": {"schema_file": SCHEMA_FILE},
                      "comment": "Links a platform login redirect back to the workspace (short-lived)"}

    state: Mapped[str] = mapped_column(String(64), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    integration: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"
    __table_args__ = {"info": {"schema_file": SCHEMA_FILE}, "comment": "Notifications received from platforms"}

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(64), index=True)
    payload: Mapped[Any] = mapped_column(Json)
    received_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
