from __future__ import annotations

import json
from datetime import datetime, timezone
import firebase_admin
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials
from flask import current_app, session, redirect, url_for, request
import requests
from functools import wraps

from database import db
from models import User, UserSettings


class AuthService:
    def ensure_firebase(self) -> None:
        if firebase_admin._apps:
            return
        raw = current_app.config.get("FIREBASE_SERVICE_ACCOUNT_JSON", "")
        project_id = current_app.config.get("FIREBASE_PROJECT_ID") or None
        try:
            if raw:
                service_account = json.loads(raw)
                cred = credentials.Certificate(service_account)
                firebase_admin.initialize_app(cred, {"projectId": project_id} if project_id else None)
            else:
                # Fall back to Application Default Credentials (ADC) if available
                adc = credentials.ApplicationDefault()
                firebase_admin.initialize_app(adc, {"projectId": project_id} if project_id else None)
        except Exception as exc:
            current_app.logger.exception("Failed to initialize Firebase Admin SDK: %s", exc)

    def verify_id_token(self, id_token: str) -> dict:
        if not id_token:
            raise ValueError("Missing Firebase ID token.")

        self.ensure_firebase()
        try:
            return firebase_auth.verify_id_token(id_token)
        except Exception as exc:
            current_app.logger.warning("Admin SDK token verification failed: %s", exc)
            return self._verify_id_token_with_rest(id_token)

    def _verify_id_token_with_rest(self, id_token: str) -> dict:
        """Verify Firebase web tokens when Admin credentials are not available."""
        api_key = current_app.config.get("FIREBASE_API_KEY")
        if not api_key:
            raise ValueError("FIREBASE_API_KEY is required for Firebase web token verification.")

        url = f"https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={api_key}"
        try:
            response = requests.post(url, json={"idToken": id_token}, timeout=10)
            payload = response.json() if response.content else {}
        except requests.RequestException as exc:
            current_app.logger.exception("Firebase REST token verification request failed: %s", exc)
            raise ValueError("Could not verify Firebase session. Please try again.") from exc

        if response.status_code >= 400:
            error = payload.get("error", {}).get("message", "Firebase token verification failed.")
            current_app.logger.warning("Firebase REST token verification rejected token: %s", error)
            raise ValueError("Firebase session expired or is invalid. Please sign in again.")

        users = payload.get("users") or []
        if not users:
            raise ValueError("Firebase token lookup returned no user.")

        user = users[0]
        email = user.get("email") or ""
        return {
            "uid": user.get("localId"),
            "email": email,
            "name": user.get("displayName") or (email.split("@")[0] if email else "SmartAI User"),
            "picture": user.get("photoUrl"),
            "email_verified": user.get("emailVerified", False),
        }

    def sync_firebase_user(self, decoded: dict, role: str | None = None) -> User:
        uid = decoded.get("uid")
        email = decoded.get("email", "")
        if not uid or not email:
            raise ValueError("Firebase token did not include a UID and email.")
        user = User.query.filter_by(firebase_uid=uid).first()
        if not user:
            user = User(
                firebase_uid=uid,
                email=email,
                name=decoded.get("name") or email.split("@")[0],
                photo=decoded.get("picture"),
                role=role or "Student",
            )
            db.session.add(user)
            db.session.flush()
            db.session.add(UserSettings(user_id=user.id))
        else:
            user.name = decoded.get("name") or user.name
            user.email = email
            user.photo = decoded.get("picture") or user.photo
            user.last_login = datetime.now(timezone.utc)
            if role:
                user.role = role
        db.session.commit()
        return user

    def current_user(self) -> User | None:
        user_id = session.get("user_id")
        if not user_id:
            return None
        return db.session.get(User, user_id)

    def login_session(self, user: User) -> None:
        session["user_id"] = user.id
        session.permanent = True


def login_required(redirect_login: bool = True):
    """Decorator to protect routes requiring authentication.

    For API routes (starting with `/api/`) returns a JSON 401 response.
    For regular routes redirects to the login page when `redirect_login` is True.
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = AuthService().current_user()
            if user:
                return fn(*args, **kwargs)
            from services.response_service import api_response

            if request.path.startswith("/api/"):
                return api_response(False, "Authentication required.", status=401)
            if redirect_login:
                return redirect(url_for("main.login"))
            return api_response(False, "Authentication required.", status=401)

        return wrapper

    return decorator
