from __future__ import annotations

from datetime import datetime, timezone

from flask import jsonify


def api_response(success: bool, message: str, data: dict | list | None = None, status: int = 200):
    payload = {
        "success": success,
        "message": message,
        "data": data or {},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    return jsonify(payload), status
