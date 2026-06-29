from __future__ import annotations

import re
from pathlib import Path

from flask import current_app

from database import db
from models import Conversation, Favorite, Message, Summary, User, utc_now


class MemoryService:
    def get_or_create_conversation(
        self, user_id: int, conversation_id: int | None, workspace: str
    ) -> Conversation:
        if conversation_id:
            conversation = Conversation.query.filter_by(id=conversation_id, user_id=user_id).first()
            if conversation:
                if conversation.workspace != workspace:
                    conversation.workspace = workspace
                return conversation

        conversation = Conversation(user_id=user_id, workspace=workspace, title="New Workspace")
        db.session.add(conversation)
        db.session.commit()
        return conversation

    def save_message(
        self,
        conversation_id: int,
        sender: str,
        message: str,
        html: str | None = None,
        tokens: int = 0,
    ) -> Message:
        item = Message(
            conversation_id=conversation_id,
            sender=sender,
            message=message,
            html=html,
            tokens=tokens,
        )
        db.session.add(item)
        conversation = db.session.get(Conversation, conversation_id)
        if conversation:
            conversation.updated_at = utc_now()
        db.session.commit()
        return item

    def recent_context(self, conversation: Conversation, limit: int = 20) -> str:
        messages = (
            Message.query.filter_by(conversation_id=conversation.id)
            .order_by(Message.timestamp.desc())
            .limit(limit)
            .all()
        )
        ordered = list(reversed(messages))
        summary = conversation.summary.summary if conversation.summary else ""
        lines = [f"Conversation summary: {summary}"] if summary else []
        for message in ordered:
            lines.append(f"{message.sender.title()}: {message.message}")
        return "\n".join(lines)

    def refresh_summary(self, conversation: Conversation) -> None:
        messages = conversation.messages[-8:]
        content = " ".join(message.message for message in messages)
        if not content:
            return
        words = re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{2,}", content.lower())
        stop = {"the", "and", "for", "with", "that", "this", "from", "you", "are", "can"}
        keywords = []
        for word in words:
            if word not in stop and word not in keywords:
                keywords.append(word)
            if len(keywords) == 8:
                break
        summary_text = self._summarize_text(content)

        existing = conversation.summary
        if existing:
            existing.summary = summary_text
            existing.keywords = ", ".join(keywords)
            existing.workspace = conversation.workspace
        else:
            db.session.add(
                Summary(
                    conversation_id=conversation.id,
                    summary=summary_text,
                    keywords=", ".join(keywords),
                    workspace=conversation.workspace,
                )
            )
        if conversation.title == "New Workspace":
            conversation.title = self.generate_title(content, conversation.workspace)
        db.session.commit()

    def generate_title(self, text: str, workspace: str) -> str:
        clean = re.sub(r"\s+", " ", text).strip()
        clean = re.sub(r"[^A-Za-z0-9 +#.-]", "", clean)
        title = " ".join(clean.split()[:5]) or workspace.title()
        return title[:70]

    def list_conversations(self, user_id: int, query: str = "") -> list[Conversation]:
        base = Conversation.query.filter_by(user_id=user_id)
        if query:
            like = f"%{query}%"
            base = base.filter(
                db.or_(
                    Conversation.title.ilike(like),
                    Conversation.workspace.ilike(like),
                    Conversation.messages.any(Message.message.ilike(like)),
                    Conversation.summary.has(Summary.keywords.ilike(like)),
                )
            )
        return base.order_by(Conversation.is_pinned.desc(), Conversation.updated_at.desc()).all()

    def set_pin(self, user_id: int, conversation_id: int, pinned: bool) -> bool:
        conversation = Conversation.query.filter_by(id=conversation_id, user_id=user_id).first()
        if not conversation:
            return False
        conversation.is_pinned = pinned
        db.session.commit()
        return True

    def set_favorite(self, user_id: int, conversation_id: int, favorite: bool) -> bool:
        conversation = Conversation.query.filter_by(id=conversation_id, user_id=user_id).first()
        if not conversation:
            return False
        conversation.is_favorite = favorite
        existing = Favorite.query.filter_by(user_id=user_id, conversation_id=conversation_id).first()
        if favorite and not existing:
            db.session.add(Favorite(user_id=user_id, conversation_id=conversation_id))
        if not favorite and existing:
            db.session.delete(existing)
        db.session.commit()
        return True

    def delete_conversation(self, user_id: int, conversation_id: int) -> bool:
        conversation = Conversation.query.filter_by(id=conversation_id, user_id=user_id).first()
        if not conversation:
            return False
        db.session.delete(conversation)
        db.session.commit()
        return True

    def export_conversation(self, user_id: int, conversation_id: int, export_type: str) -> Path | None:
        conversation = Conversation.query.filter_by(id=conversation_id, user_id=user_id).first()
        if not conversation:
            return None
        safe_title = re.sub(r"[^A-Za-z0-9_-]+", "-", conversation.title).strip("-").lower()
        suffix = "md" if export_type == "markdown" else "txt"
        path = Path(current_app.config["EXPORT_FOLDER"]) / f"{safe_title or 'conversation'}-{conversation.id}.{suffix}"
        lines = [f"# {conversation.title}", "", f"Workspace: {conversation.workspace}", ""]
        for message in conversation.messages:
            lines.extend([f"## {message.sender.title()} - {message.timestamp:%Y-%m-%d %H:%M}", message.message, ""])
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def stats(self, user: User) -> dict:
        conversations = Conversation.query.filter_by(user_id=user.id).all()
        total_messages = (
            db.session.query(Message)
            .join(Conversation)
            .filter(Conversation.user_id == user.id)
            .count()
        )
        favorite = max(
            (conversation.workspace for conversation in conversations),
            key=lambda item: sum(1 for c in conversations if c.workspace == item),
            default="general",
        )
        return {
            "conversation_count": len(conversations),
            "message_count": total_messages,
            "pinned_count": sum(1 for c in conversations if c.is_pinned),
            "favorite_count": sum(1 for c in conversations if c.is_favorite),
            "favorite_workspace": favorite.title(),
            "hours_saved": max(1, total_messages * 3 // 60),
        }

    def _summarize_text(self, text: str) -> str:
        clean = re.sub(r"\s+", " ", text).strip()
        if len(clean) <= 180:
            return clean
        return f"{clean[:177].rstrip()}..."
