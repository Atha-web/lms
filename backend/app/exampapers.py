"""Forecast and term-exam paper sets (app/data/papers/*.json). Original questions written to mirror the structure
of the real A/L papers (see analysis/blueprint.py). Loaded from disk; answers are never sent before submission."""
import json
from functools import lru_cache
from pathlib import Path

PAPER_DIR = Path(__file__).parent / "data" / "papers"


@lru_cache(maxsize=1)
def load_all() -> dict[str, dict]:
    papers = {}
    for f in sorted(PAPER_DIR.glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        papers[p["id"]] = p
    return papers


def summary(p: dict) -> dict:
    p1, p2 = p["paper1"]["questions"], p["paper2"]["questions"]
    return {"id": p["id"], "subject": p["subject"], "kind": p["kind"], "title": p["title"], "grade": p["grade"],
            "term": p["term"], "year_forecast": p["year_forecast"], "duration_minutes": p["duration_minutes"],
            "paper1_items": len(p1), "paper1_marks": sum(q["marks"] for q in p1),
            "paper2_questions": len(p2), "paper2_answer_n": p["paper2"]["answer_n"],
            "paper2_marks_per_question": p2[0]["marks"] if p2 else 0}


def public(p: dict) -> dict:
    """The paper without answers, explanations or marking schemes."""
    p1 = [{k: q[k] for k in ("no", "type", "marks", "topic", "text", "options") if k in q} for q in p["paper1"]["questions"]]
    p2 = [{"no": q["no"], "marks": q["marks"], "topic": q["topic"], "text": q["text"],
           "parts": [{k: x[k] for k in ("label", "marks", "text")} for x in q["parts"]]} for q in p["paper2"]["questions"]]
    return {**summary(p), "instructions": p["instructions"], "blueprint_notes": p["blueprint_notes"],
            "paper1": {"instructions": p["paper1"]["instructions"], "questions": p1},
            "paper2": {"instructions": p["paper2"]["instructions"], "answer_n": p["paper2"]["answer_n"], "questions": p2}}


def problems(p: dict, vocab: set[str] | None = None) -> list[str]:
    """Structural validation used by scripts/validate_papers.py and the tests."""
    out = []
    pid = p.get("id", "?")
    for q in p["paper1"]["questions"]:
        if not q["text"].strip():
            out.append(f"{pid} P1 {q['no']}: empty text")
        if q["type"] == "mcq":
            allowed = (4, 5) if str(p.get("subject", "")).startswith("ol-") else (5,)
            if len(q.get("options", [])) not in allowed or not 0 <= q.get("answer_index", -1) < len(q.get("options", [])):
                out.append(f"{pid} P1 {q['no']}: bad options/answer_index")
        elif not q.get("model_answer", "").strip():
            out.append(f"{pid} P1 {q['no']}: short item without model_answer")
        if vocab and q["topic"] not in vocab:
            out.append(f"{pid} P1 {q['no']}: unknown topic {q['topic']!r}")
    for q in p["paper2"]["questions"]:
        if sum(x["marks"] for x in q["parts"]) != q["marks"]:
            out.append(f"{pid} P2 {q['no']}: parts sum {sum(x['marks'] for x in q['parts'])} != {q['marks']}")
        for x in q["parts"]:
            if not x["text"].strip() or not x["model_answer"].strip():
                out.append(f"{pid} P2 {q['no']}{x['label']}: empty text/model_answer")
        if vocab and q["topic"] not in vocab:
            out.append(f"{pid} P2 {q['no']}: unknown topic {q['topic']!r}")
    if p["paper2"]["answer_n"] > len(p["paper2"]["questions"]):
        out.append(f"{pid}: answer_n exceeds question count")
    return out
