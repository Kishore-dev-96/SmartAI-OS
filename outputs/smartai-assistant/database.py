from __future__ import annotations

from flask import Flask
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


def init_database(app: Flask) -> None:
    with app.app_context():
        import models  # noqa: F401

        db.create_all()
