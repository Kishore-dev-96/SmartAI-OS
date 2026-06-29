from __future__ import annotations

from flask import Blueprint, request, session

from services.auth_service import AuthService
from services.response_service import api_response


auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/api/auth/session")
def create_session():
    payload = request.get_json(silent=True) or {}
    token = payload.get("idToken", "")
    role = payload.get("role")
    service = AuthService()

    if not token:
        return api_response(False, "Firebase authentication is required.", status=401)

    try:
        decoded = service.verify_id_token(token)
        user = service.sync_firebase_user(decoded, role=role)
        service.login_session(user)
        return api_response(True, "Authentication successful.", {"user": user.to_dict()})
    except Exception as exc:
        return api_response(False, f"Authentication failed: {exc}", status=401)


@auth_bp.post("/api/auth/logout")
def logout():
    session.clear()
    return api_response(True, "Logged out successfully.")
