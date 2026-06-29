from __future__ import annotations

import re

import requests


LIVE_SEARCH_TERMS = {
    "today",
    "current",
    "latest",
    "weather",
    "bitcoin",
    "stock",
    "stocks",
    "news",
    "sports",
    "now",
    "recent",
}


class SearchService:
    def should_search(self, prompt: str) -> bool:
        words = set(re.findall(r"[a-zA-Z]+", prompt.lower()))
        return bool(words & LIVE_SEARCH_TERMS)

    def search(self, prompt: str) -> str:
        if not self.should_search(prompt):
            return ""
        try:
            response = requests.get(
                "https://api.duckduckgo.com/",
                params={"q": prompt, "format": "json", "no_html": "1", "skip_disambig": "1"},
                timeout=8,
            )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException:
            return "Live search was requested, but the search provider could not be reached."

        parts: list[str] = []
        if data.get("AbstractText"):
            parts.append(data["AbstractText"])
        for topic in data.get("RelatedTopics", [])[:4]:
            if isinstance(topic, dict) and topic.get("Text"):
                parts.append(topic["Text"])

        if not parts:
            return "Live search did not return a concise result. Answer cautiously and mention uncertainty."
        return "\n".join(parts[:5])
