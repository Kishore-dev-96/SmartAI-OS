from __future__ import annotations

from flask import Blueprint, redirect, render_template, request, url_for

from database import db
from services.auth_service import AuthService, login_required
from services.memory_service import MemoryService
from services.response_service import api_response


profile_bp = Blueprint("profile", __name__)


@profile_bp.get("/profile")
@login_required()
def profile():
    user = AuthService().current_user()
    return render_template("profile.html", user=user, stats=MemoryService().stats(user))


@profile_bp.post("/api/profile")
@login_required(redirect_login=False)
def update_profile():
    user = AuthService().current_user()
    payload = request.get_json(silent=True) or {}
    user.name = payload.get("name", user.name).strip() or user.name
    user.role = payload.get("role", user.role).strip() or user.role
    user.photo = payload.get("photo", user.photo)
    if user.settings:
        user.settings.preferred_language = payload.get(
            "preferred_language", user.settings.preferred_language
        )
        user.settings.timezone = payload.get("timezone", user.settings.timezone)
    db.session.commit()
    return api_response(True, "Profile updated.", {"user": user.to_dict()})
