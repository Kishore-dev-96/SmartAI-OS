from __future__ import annotations

from dataclasses import dataclass

import markdown
import requests
from flask import current_app
from pygments.formatters import HtmlFormatter


@dataclass
class GeminiResult:
    text: str
    html: str
    used_fallback: bool = False
    error_message: str = ""


class GeminiService:
    def generate(self, prompt: str) -> GeminiResult:
        api_key = current_app.config.get("GEMINI_API_KEY", "")
        model = current_app.config.get("GEMINI_MODEL", "gemini-1.5-flash")
        if not api_key:
            return GeminiResult(
                text="",
                html="",
                error_message="Gemini is not configured. Add GEMINI_API_KEY to .env and restart SmartAI.",
            )

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        try:
            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
                .strip()
            )
        except requests.Timeout:
            return GeminiResult(
                text="",
                html="",
                error_message="Gemini took too long to respond. Please retry in a moment.",
            )
        except (requests.RequestException, KeyError, IndexError, ValueError):
            return GeminiResult(
                text="",
                html="",
                error_message="SmartAI could not reach Gemini right now. Your message was saved; please retry.",
            )

        if not text:
            return GeminiResult(
                text="",
                html="",
                error_message="Gemini returned an empty response. Try rephrasing your request.",
            )
        return GeminiResult(text=text, html=self.render_markdown(text))

    def render_markdown(self, text: str) -> str:
        return markdown.markdown(
            text,
            extensions=["extra", "codehilite", "fenced_code", "tables", "sane_lists"],
            extension_configs={
                "codehilite": {
                    "css_class": "codehilite",
                    "guess_lang": False,
                    "linenums": False,
                }
            },
            output_format="html5",
        )

    def code_css(self) -> str:
        return HtmlFormatter(style="friendly").get_style_defs(".codehilite")

    def status(self) -> dict:
        return {
            "configured": bool(current_app.config.get("GEMINI_API_KEY", "")),
            "model": current_app.config.get("GEMINI_MODEL", "gemini-1.5-flash"),
        }
