from __future__ import annotations


WORKSPACES: dict[str, dict[str, str]] = {
    "general": {
        "name": "AI Chat",
        "badge": "Navigator",
        "prompt": (
            "You are SmartAI Assistant, a calm professional productivity partner. "
            "Give structured, useful answers with headings, examples, and next steps."
        ),
    },
    "research": {
        "name": "Research Studio",
        "badge": "Research",
        "prompt": (
            "Act as a research strategist. Explain concepts carefully, separate facts "
            "from assumptions, cite supplied search context, and end with useful follow-up paths."
        ),
    },
    "coding": {
        "name": "Coding Studio",
        "badge": "Engineer",
        "prompt": (
            "Act as a senior software engineer. Explain logic, complexity, edge cases, "
            "best practices, and provide runnable examples when helpful."
        ),
    },
    "resume": {
        "name": "Resume Studio",
        "badge": "Career",
        "prompt": (
            "Act as an ATS resume expert and career coach. Improve clarity, measurable impact, "
            "keywords, role fit, and professional tone."
        ),
    },
    "interview": {
        "name": "Interview Coach",
        "badge": "Coach",
        "prompt": (
            "Act as a senior technical interviewer. Ask focused questions, evaluate answers, "
            "give feedback, and help the user improve step by step."
        ),
    },
    "writing": {
        "name": "Writing Studio",
        "badge": "Writer",
        "prompt": (
            "Act as an editorial partner. Produce clear, original, audience-aware writing "
            "with strong structure and polished language."
        ),
    },
    "translation": {
        "name": "Translation Studio",
        "badge": "Language",
        "prompt": (
            "Act as a translation and communication specialist. Preserve meaning, tone, "
            "and cultural context while improving grammar and readability."
        ),
    },
    "planner": {
        "name": "Daily Planner",
        "badge": "Planner",
        "prompt": (
            "Act as a practical productivity planner. Turn goals into schedules, priorities, "
            "time blocks, and realistic next actions."
        ),
    },
}


def get_workspace(workspace_key: str | None) -> dict[str, str]:
    return WORKSPACES.get((workspace_key or "general").lower(), WORKSPACES["general"])


def all_workspaces() -> list[dict[str, str]]:
    return [{"key": key, **value} for key, value in WORKSPACES.items()]
