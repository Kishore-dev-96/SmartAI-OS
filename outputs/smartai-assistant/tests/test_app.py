from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app import create_app
from config import Config
from database import db


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    UPLOAD_FOLDER = tempfile.mkdtemp()
    EXPORT_FOLDER = tempfile.mkdtemp()
    LOG_FOLDER = tempfile.mkdtemp()
    GEMINI_API_KEY = ""


class SmartAITestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.drop_all()

    def test_landing_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"AI That Learns With You", response.data)

    def test_demo_session_and_chat_fallback(self):
        login = self.client.post("/api/auth/session", json={})
        self.assertEqual(login.status_code, 200)
        chat = self.client.post(
            "/api/chat",
            json={"message": "Explain Python decorators", "workspace": "coding"},
        )
        payload = chat.get_json()
        self.assertEqual(chat.status_code, 200)
        self.assertTrue(payload["success"])
        self.assertIn("conversation", payload["data"])


if __name__ == "__main__":
    unittest.main()
