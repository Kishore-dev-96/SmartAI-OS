from __future__ import annotations

from pathlib import Path

from docx import Document
from flask import current_app
from PyPDF2 import PdfReader
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


class UploadService:
    def allowed(self, filename: str) -> bool:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        return ext in current_app.config["ALLOWED_UPLOAD_EXTENSIONS"]

    def save(self, file: FileStorage) -> Path:
        filename = secure_filename(file.filename or "upload")
        path = Path(current_app.config["UPLOAD_FOLDER"]) / filename
        file.save(path)
        return path

    def extract_text(self, path: Path) -> str:
        ext = path.suffix.lower()
        if ext == ".pdf":
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if ext == ".docx":
            document = Document(str(path))
            return "\n".join(paragraph.text for paragraph in document.paragraphs)
        if ext in {".txt", ".csv"}:
            return path.read_text(encoding="utf-8", errors="ignore")
        if ext in {".png", ".jpg", ".jpeg"}:
            return "Image uploaded. Gemini Vision can analyze this file when a vision model is configured."
        return ""
