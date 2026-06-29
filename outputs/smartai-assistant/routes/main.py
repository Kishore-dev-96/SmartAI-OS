from __future__ import annotations

from flask import Blueprint, current_app, render_template

from services.gemini_service import GeminiService
from services.workspace_service import all_workspaces
from services.response_service import api_response


main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def landing():
    firebase_config = {
        "apiKey": current_app.config["FIREBASE_API_KEY"],
        "authDomain": current_app.config["FIREBASE_AUTH_DOMAIN"],
        "projectId": current_app.config["FIREBASE_PROJECT_ID"],
        "storageBucket": current_app.config["FIREBASE_STORAGE_BUCKET"],
        "messagingSenderId": current_app.config["FIREBASE_MESSAGING_SENDER_ID"],
        "appId": current_app.config["FIREBASE_APP_ID"],
        "measurementId": current_app.config["FIREBASE_MEASUREMENT_ID"],
    }
    return render_template(
        "landing.html",
        workspaces=all_workspaces(),
        firebase_config=firebase_config,
        code_css=GeminiService().code_css(),
    )


@main_bp.get("/login")
def login():
    return render_template("auth.html", mode="login")


@main_bp.get("/signup")
def signup():
    return render_template("auth.html", mode="signup")


@main_bp.get("/forgot-password")
def forgot_password():
    return render_template("auth.html", mode="forgot")


@main_bp.get("/api/debug/firebase")
def debug_firebase():
    cfg = {
        "apiKey": current_app.config.get("FIREBASE_API_KEY", ""),
        "projectId": current_app.config.get("FIREBASE_PROJECT_ID", ""),
        "appId": current_app.config.get("FIREBASE_APP_ID", ""),
    }
    present = {k: bool(v) for k, v in cfg.items()}
    # Do not expose service account secret; only report presence and values of client config
    return api_response(True, "Firebase config inspected.", {"present": present, "config": cfg})
