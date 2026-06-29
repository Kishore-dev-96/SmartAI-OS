from __future__ import annotations

from flask import Blueprint, Response, current_app, redirect, render_template, request, send_file, stream_with_context, url_for

from database import db
from models import Conversation
from services.auth_service import AuthService, login_required
from services.gemini_service import GeminiService
from services.memory_service import MemoryService
from services.response_service import api_response
from services.search_service import SearchService
from services.upload_service import UploadService
from services.workspace_service import all_workspaces, get_workspace


chat_bp = Blueprint("chat", __name__)


@chat_bp.get("/chat")
@login_required()
def chat_page():
    user = AuthService().current_user()
    memory = MemoryService()
    conversation_id = request.args.get("conversation_id", type=int)
    conversation = None
    if conversation_id:
        conversation = Conversation.query.filter_by(id=conversation_id, user_id=user.id).first()
    return render_template(
        "chat.html",
        user=user,
        workspaces=all_workspaces(),
        conversations=memory.list_conversations(user.id)[:20],
        active_conversation=conversation,
    )


@chat_bp.get("/api/conversations")
@login_required(redirect_login=False)
def list_conversations():
    user = AuthService().current_user()
    query = request.args.get("q", "")
    conversations = [
        item.to_dict() for item in MemoryService().list_conversations(user.id, query=query)
    ]
    return api_response(True, "Conversations loaded.", {"conversations": conversations})


@chat_bp.get("/api/conversations/<int:conversation_id>")
@login_required(redirect_login=False)
def get_conversation(conversation_id: int):
    user = AuthService().current_user()
    conversation = Conversation.query.filter_by(id=conversation_id, user_id=user.id).first()
    if not conversation:
        return api_response(False, "Conversation not found.", status=404)
    return api_response(
        True,
        "Conversation loaded.",
        {
            "conversation": conversation.to_dict(),
            "messages": [message.to_dict() for message in conversation.messages],
        },
    )


@chat_bp.post("/api/chat")
@login_required(redirect_login=False)
def chat_api():
    user = AuthService().current_user()

    payload = request.get_json(silent=True) or {}
    prompt = (payload.get("message") or "").strip()
    workspace_key = (payload.get("workspace") or "general").lower()
    conversation_id = payload.get("conversation_id")
    if not prompt:
        return api_response(False, "Message is required.", status=400)

    memory = MemoryService()
    conversation = memory.get_or_create_conversation(user.id, conversation_id, workspace_key)
    workspace = get_workspace(workspace_key)
    search_service = SearchService()
    live_context = search_service.search(prompt)
    context = memory.recent_context(conversation)
    settings = user.settings.to_dict() if user.settings else {}

    final_prompt = build_prompt(
        workspace_prompt=workspace["prompt"],
        context=context,
        live_context=live_context,
        user_prompt=prompt,
        personalization={
            "role": user.role,
            "preferred_language": settings.get("preferred_language", "English"),
            "font_size": settings.get("font_size", "Medium"),
        },
    )

    memory.save_message(conversation.id, "user", prompt)
    result = GeminiService().generate(final_prompt)
    if result.error_message:
        return api_response(
            False,
            result.error_message,
            {
                "conversation": conversation.to_dict(),
                "retry_available": True,
                "gemini": GeminiService().status(),
            },
            status=503,
        )

    ai_message = memory.save_message(
        conversation.id,
        "assistant",
        result.text,
        html=result.html,
        tokens=max(1, len(result.text.split())),
    )
    memory.refresh_summary(conversation)

    return api_response(
        True,
        "Response generated.",
        {
            "conversation": conversation.to_dict(),
            "message": ai_message.to_dict(),
            "live_search_used": bool(live_context),
            "fallback_used": result.used_fallback,
            "suggestions": suggestions_for(workspace_key),
        },
    )


@chat_bp.get("/api/chat/status")
@login_required(redirect_login=False)
def chat_status():
    return api_response(
        True,
        "Chat status loaded.",
        {
            "gemini": GeminiService().status(),
            "live_search_enabled": current_app.config.get("LIVE_SEARCH_ENABLED", False),
        },
    )


@chat_bp.post("/api/chat/stream")
@login_required(redirect_login=False)
def chat_stream():
    """SSE-compatible status stream for the chat client.

    The main response still comes from /api/chat so existing conversation memory stays
    consistent; this endpoint gives the UI a production-ready streaming surface.
    """
    payload = request.get_json(silent=True) or {}
    prompt = (payload.get("message") or "").strip()
    if not prompt:
        return api_response(False, "Message is required.", status=400)

    def event_stream():
        yield "event: status\ndata: Connecting to SmartAI\n\n"
        yield "event: status\ndata: Preparing workspace memory\n\n"
        yield "event: status\ndata: Waiting for Gemini\n\n"

    return Response(stream_with_context(event_stream()), mimetype="text/event-stream")


@chat_bp.post("/api/conversations/<int:conversation_id>/pin")
@login_required(redirect_login=False)
def pin_conversation(conversation_id: int):
    user = AuthService().current_user()
    pinned = bool((request.get_json(silent=True) or {}).get("pinned", True))
    if MemoryService().set_pin(user.id, conversation_id, pinned):
        return api_response(True, "Conversation pin updated.")
    return api_response(False, "Conversation not found.", status=404)


@chat_bp.post("/api/conversations/<int:conversation_id>/favorite")
@login_required(redirect_login=False)
def favorite_conversation(conversation_id: int):
    user = AuthService().current_user()
    favorite = bool((request.get_json(silent=True) or {}).get("favorite", True))
    if MemoryService().set_favorite(user.id, conversation_id, favorite):
        return api_response(True, "Favorite updated.")
    return api_response(False, "Conversation not found.", status=404)


@chat_bp.delete("/api/conversations/<int:conversation_id>")
@login_required(redirect_login=False)
def delete_conversation(conversation_id: int):
    user = AuthService().current_user()
    if MemoryService().delete_conversation(user.id, conversation_id):
        return api_response(True, "Conversation deleted.")
    return api_response(False, "Conversation not found.", status=404)


@chat_bp.get("/export/<int:conversation_id>/<export_type>")
@login_required()
def export_conversation(conversation_id: int, export_type: str):
    if export_type not in {"markdown", "text"}:
        return api_response(False, "Unsupported export format.", status=400)
    user = AuthService().current_user()
    path = MemoryService().export_conversation(user.id, conversation_id, export_type)
    if not path:
        return api_response(False, "Conversation not found.", status=404)
    return send_file(path, as_attachment=True)


@chat_bp.post("/api/upload")
@login_required(redirect_login=False)
def upload_file():
    file = request.files.get("file")
    if not file:
        return api_response(False, "Upload file is required.", status=400)
    service = UploadService()
    if not service.allowed(file.filename or ""):
        return api_response(False, "Unsupported file type.", status=400)
    path = service.save(file)
    extracted = service.extract_text(path)
    return api_response(
        True,
        "File uploaded and analyzed.",
        {"filename": path.name, "preview": extracted[:1200]},
    )


@chat_bp.post("/api/search")
def search_api():
    prompt = (request.get_json(silent=True) or {}).get("query", "")
    result = SearchService().search(prompt)
    return api_response(True, "Search completed.", {"result": result})


@chat_bp.get("/api/workspace")
def workspace_api():
    return api_response(True, "Workspaces loaded.", {"workspaces": all_workspaces()})


def build_prompt(
    workspace_prompt: str,
    context: str,
    live_context: str,
    user_prompt: str,
    personalization: dict,
) -> str:
    return "\n\n".join(
        part
        for part in [
            f"Workspace instruction:\n{workspace_prompt}",
            (
                "User personalization:\n"
                f"Role: {personalization.get('role')}\n"
                f"Preferred language: {personalization.get('preferred_language')}\n"
                f"Reading size preference: {personalization.get('font_size')}"
            ),
            f"Conversation memory:\n{context}" if context else "",
            f"Live search context:\n{live_context}" if live_context else "",
            f"Current user request:\n{user_prompt}",
            "Format the response with readable markdown, practical examples, and clear next steps.",
        ]
        if part
    )


def suggestions_for(workspace: str) -> list[str]:
    catalog = {
        "coding": ["Show an example", "Explain the complexity", "Add tests"],
        "research": ["Create a summary", "Compare viewpoints", "List key terms"],
        "resume": ["Optimize for ATS", "Rewrite with metrics", "Create cover letter"],
        "interview": ["Ask a follow-up", "Score my answer", "Give a model answer"],
        "translation": ["Make it formal", "Explain grammar", "Translate to Hindi"],
        "planner": ["Make a timetable", "Prioritize tasks", "Break into milestones"],
    }
    return catalog.get(workspace, ["Explain simply", "Show examples", "Continue this idea"])
