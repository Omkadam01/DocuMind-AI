"""Research Studio: hierarchical summarization, cross-document comparison, findings, and gaps."""

from __future__ import annotations

from typing import Dict, List, Sequence

from app.rag.prompts import INJECTION_GUARD
from app.services.llm import LLMService, LLMUnavailableError

TASK_INSTRUCTIONS = {
    "summary": (
        "Produce a structured executive summary covering: Purpose & Scope, Core Arguments/Findings, "
        "Key Evidence with [C#] citations, Quantitative Figures (only if present in source), and Takeaways."
    ),
    "compare": (
        "Compare the selected documents side by side. Include a Markdown comparison table "
        "(Dimension | Each Document), Areas of Agreement, Key Differences, Contradictions, and a Synthesis with [C#] citations."
    ),
    "findings": (
        "Extract the most important findings as a numbered list. For each finding provide: "
        "Claim, Supporting Evidence quote/summary with [C#] citation, and Practical Implication."
    ),
    "contradictions": (
        "Identify any contradictions, tensions, divergent assumptions, or conflicting numbers across the documents. "
        "If no contradictions are present, explicitly state that and list the closest points of divergence. Cite [C#]."
    ),
    "methodology": (
        "Extract the methodology, experimental setup, data sources, evaluation metrics, tools, and stated limitations "
        "from the documents. Cite [C#]."
    ),
    "gaps": (
        "Identify open questions, missing evidence, methodological gaps, and concrete follow-up research directions "
        "grounded in the provided text. Cite [C#]."
    ),
    "table": (
        "Extract structured facts, entities, metrics, dates, or requirements into a clean Markdown table with a "
        "Citation column referencing [C#]."
    ),
}


def _build_budgeted_context(
    documents: Sequence[Dict],
    pages_by_doc: Dict[str, List[Dict]],
    max_total_chars: int = 18000,
) -> tuple[str, List[Dict]]:
    """
    Budget-aware sampling across ALL pages (start, middle, end) of each selected document
    so large documents are not represented only by their first few thousand characters.
    """
    if not documents:
        return "", []
    per_doc_budget = max(1600, max_total_chars // len(documents))
    blocks = []
    citations = []
    cid = 1

    for doc in documents:
        doc_id = doc["id"]
        fname = doc["display_name"]
        pages = pages_by_doc.get(doc_id, [])
        if not pages:
            continue

        # Select representative pages across the full length
        n = len(pages)
        if n <= 6:
            chosen = pages
        else:
            step = max(1, (n - 1) // 5)
            indices = sorted(set(list(range(0, n, step)) + [n - 1]))[:6]
            chosen = [pages[i] for i in indices]

        per_page = max(220, per_doc_budget // max(1, len(chosen)))
        for p in chosen:
            excerpt = (p["text"] or "").strip()[:per_page]
            if not excerpt:
                continue
            ref_id = f"C{cid}"
            cid += 1
            blocks.append(f"[{ref_id}] {fname} (Page {p['page_number']})\n{excerpt}")
            citations.append(
                {
                    "id": ref_id,
                    "kind": "document",
                    "document_id": doc_id,
                    "filename": fname,
                    "page_number": p["page_number"],
                    "snippet": excerpt[:320] + ("…" if len(excerpt) > 320 else ""),
                    "full_text": excerpt,
                }
            )
    return "\n\n---\n\n".join(blocks), citations


def run_research_task(
    llm: LLMService,
    task: str,
    documents: Sequence[Dict],
    pages_by_doc: Dict[str, List[Dict]],
    custom_focus: str = "",
    model: str | None = None,
) -> Dict:
    task_key = task if task in TASK_INSTRUCTIONS else "summary"
    context_text, citations = _build_budgeted_context(documents, pages_by_doc)
    if not context_text:
        return {
            "task": task_key,
            "content": "No readable document text is available for analysis.",
            "citations": [],
            "model": model or llm.default_model,
            "live_generated": False,
        }

    focus_line = f"\nAdditional user focus: {custom_focus.strip()}" if custom_focus.strip() else ""
    messages = [
        {
            "role": "system",
            "content": (
                "You are DocuMind AI Research Studio, a rigorous academic and technical analyst.\n"
                f"{INJECTION_GUARD}\n"
                f"TASK: {TASK_INSTRUCTIONS[task_key]}\n"
                "Do not fabricate facts, numbers, or citations. Only cite IDs present in the context."
            ),
        },
        {
            "role": "user",
            "content": f"<document_context>\n{context_text}\n</document_context>{focus_line}",
        },
    ]

    try:
        output = llm.complete(messages, model=model, temperature=0.2, max_tokens=2200)
        return {
            "task": task_key,
            "content": output,
            "citations": citations,
            "model": model or llm.default_model,
            "live_generated": True,
        }
    except LLMUnavailableError as exc:
        raise exc
