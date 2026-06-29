from __future__ import annotations

from flask import Blueprint, redirect, render_template, url_for

from services.auth_service import AuthService, login_required
from services.memory_service import MemoryService
from services.workspace_service import all_workspaces


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/dashboard")
@login_required()
def dashboard():
    user = AuthService().current_user()
    memory = MemoryService()
    conversations = memory.list_conversations(user.id)
    return render_template(
        "dashboard.html",
        user=user,
        stats=memory.stats(user),
        conversations=conversations[:8],
        workspaces=all_workspaces(),
    )
