"""Study Studio: document-grounded flashcards, MCQs, quizzes, notes, and definitions."""

from __future__ import annotations

import json
import re
from typing import Dict, List, Sequence

from app.rag.prompts import INJECTION_GUARD
from app.services.llm import LLMService
from app.services.research import _build_budgeted_context


def _extract_json_array(raw: str):
    cleaned = raw.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start != -1 and end != -1 and end > start:
        return json.loads(cleaned[start : end + 1])
    return json.loads(cleaned)


def generate_study_material(
    llm: LLMService,
    mode: str,
    documents: Sequence[Dict],
    pages_by_doc: Dict[str, List[Dict]],
    difficulty: str = "intermediate",
    count: int = 6,
    topic: str = "",
    model: str | None = None,
) -> Dict:
    count = max(2, min(12, count))
    difficulty = difficulty if difficulty in ("beginner", "intermediate", "advanced") else "intermediate"
    context_text, citations = _build_budgeted_context(documents, pages_by_doc, max_total_chars=14000)

    topic_clause = f" Focus especially on: {topic.strip()}." if topic.strip() else ""
    source_clause = (
        f"<document_context>\n{context_text}\n</document_context>"
        if context_text
        else "No documents provided. Use general accurate knowledge."
    )

    if mode == "flashcards":
        instruction = (
            f"Generate {count} concise flashcards at {difficulty} difficulty.{topic_clause} "
            'Return ONLY a valid JSON array of objects: [{"front": "...", "back": "...", "citation": "C1"}].'
        )
    elif mode == "quiz":
        instruction = (
            f"Generate {count} multiple-choice questions at {difficulty} difficulty.{topic_clause} "
            "Return ONLY a valid JSON array of objects: "
            '[{"question": "...", "options": ["A", "B", "C", "D"], "correct_index": 0, '
            '"explanation": "...", "citation": "C1"}].'
        )
    elif mode == "definitions":
        instruction = (
            f"Extract {count} key terms and definitions at {difficulty} difficulty.{topic_clause} "
            'Return ONLY a valid JSON array of objects: [{"term": "...", "definition": "...", "citation": "C1"}].'
        )
    else:
        mode = "notes"
        instruction = (
            f"Create structured study notes at {difficulty} difficulty.{topic_clause} "
            "Use Markdown with Key Concepts, Core Explanations with [C#] citations, Examples, and Quick Review bullets."
        )

    messages = [
        {
            "role": "system",
            "content": (
                "You are DocuMind AI Study Studio, an expert educator.\n"
                f"{INJECTION_GUARD}\n"
                f"{instruction}\n"
                "Ground claims in the provided documents whenever available and never invent citations."
            ),
        },
        {"role": "user", "content": source_clause},
    ]

    output = llm.complete(messages, model=model, temperature=0.3, max_tokens=2200)
    items = None
    if mode in ("flashcards", "quiz", "definitions"):
        try:
            parsed = _extract_json_array(output.content)
            if isinstance(parsed, list):
                items = parsed
        except Exception:
            items = None

    return {
        "mode": mode,
        "difficulty": difficulty,
        "content": output.content,
        "items": items,
        "citations": citations,
        "model": output.model,
        "live_generated": True,
    }
