from __future__ import annotations

from flask import Blueprint, redirect, render_template, request, url_for

from database import db
from services.auth_service import AuthService, login_required
from services.response_service import api_response


settings_bp = Blueprint("settings", __name__)


@settings_bp.get("/settings")
@login_required()
def settings():
    user = AuthService().current_user()
    return render_template("settings.html", user=user)


@settings_bp.post("/api/settings")
@login_required(redirect_login=False)
def update_settings():
    user = AuthService().current_user()
    payload = request.get_json(silent=True) or {}
    settings_model = user.settings
    settings_model.theme = payload.get("theme", settings_model.theme)
    settings_model.language = payload.get("language", settings_model.language)
    settings_model.font_size = payload.get("font_size", settings_model.font_size)
    settings_model.notifications = bool(payload.get("notifications", settings_model.notifications))
    db.session.commit()
    return api_response(True, "Settings updated.", {"settings": settings_model.to_dict()})
