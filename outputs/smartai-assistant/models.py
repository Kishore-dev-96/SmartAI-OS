from __future__ import annotations

from datetime import datetime, timezone

from database import db


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    firebase_uid = db.Column(db.String(160), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    photo = db.Column(db.Text, nullable=True)
    role = db.Column(db.String(80), default="Student", nullable=False)
    status = db.Column(db.String(40), default="active", nullable=False)
    joined_date = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    last_login = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    conversations = db.relationship(
        "Conversation", back_populates="user", cascade="all, delete-orphan"
    )
    settings = db.relationship(
        "UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "firebase_uid": self.firebase_uid,
            "name": self.name,
            "email": self.email,
            "photo": self.photo,
            "role": self.role,
            "status": self.status,
            "joined_date": self.joined_date.isoformat(),
            "last_login": self.last_login.isoformat(),
        }


class Conversation(db.Model):
    __tablename__ = "conversations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(220), default="New Workspace", nullable=False)
    workspace = db.Column(db.String(80), default="general", nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
    is_pinned = db.Column(db.Boolean, default=False, nullable=False)
    is_favorite = db.Column(db.Boolean, default=False, nullable=False)

    user = db.relationship("User", back_populates="conversations")
    messages = db.relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.timestamp",
    )
    summary = db.relationship(
        "Summary", back_populates="conversation", uselist=False, cascade="all, delete-orphan"
    )

    def to_dict(self, include_summary: bool = True) -> dict:
        data = {
            "id": self.id,
            "title": self.title,
            "workspace": self.workspace,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_pinned": self.is_pinned,
            "is_favorite": self.is_favorite,
            "message_count": len(self.messages),
        }
        if include_summary:
            data["summary"] = self.summary.summary if self.summary else ""
            data["keywords"] = self.summary.keywords if self.summary else ""
        return data


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(
        db.Integer, db.ForeignKey("conversations.id"), nullable=False, index=True
    )
    sender = db.Column(db.String(32), nullable=False)
    message = db.Column(db.Text, nullable=False)
    html = db.Column(db.Text, nullable=True)
    tokens = db.Column(db.Integer, default=0, nullable=False)
    timestamp = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    conversation = db.relationship("Conversation", back_populates="messages")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "sender": self.sender,
            "message": self.message,
            "html": self.html,
            "tokens": self.tokens,
            "timestamp": self.timestamp.isoformat(),
        }


class Summary(db.Model):
    __tablename__ = "summaries"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(
        db.Integer, db.ForeignKey("conversations.id"), nullable=False, unique=True
    )
    summary = db.Column(db.Text, nullable=False)
    keywords = db.Column(db.Text, default="", nullable=False)
    workspace = db.Column(db.String(80), default="general", nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    conversation = db.relationship("Conversation", back_populates="summary")


class Favorite(db.Model):
    __tablename__ = "favorites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = db.Column(
        db.Integer, db.ForeignKey("conversations.id"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)


class UserSettings(db.Model):
    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    theme = db.Column(db.String(20), default="system", nullable=False)
    language = db.Column(db.String(40), default="English", nullable=False)
    notifications = db.Column(db.Boolean, default=True, nullable=False)
    font_size = db.Column(db.String(20), default="Medium", nullable=False)
    preferred_language = db.Column(db.String(40), default="English", nullable=False)
    timezone = db.Column(db.String(80), default="Asia/Calcutta", nullable=False)

    user = db.relationship("User", back_populates="settings")

    def to_dict(self) -> dict:
        return {
            "theme": self.theme,
            "language": self.language,
            "notifications": self.notifications,
            "font_size": self.font_size,
            "preferred_language": self.preferred_language,
            "timezone": self.timezone,
        }
