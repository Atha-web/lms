"""Forecast and term-exam papers: list, take (Paper I auto-graded) and reveal Paper II marking schemes."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..exampapers import load_all, public, summary
from ..models import User
from ..security import current_user

router = APIRouter(prefix="/api/exam-papers", tags=["exam-papers"])

DISCLAIMER = ("Original practice papers written to follow the structure and topic pattern of past A/L papers. "
              "Forecast papers are statistical predictions, not inside knowledge of the exam, and these are not real exam questions.")


def _paper(pid: str) -> dict:
    p = load_all().get(pid)
    if not p:
        raise HTTPException(404, "Paper not found")
    return p


@router.get("")
def list_papers(subject: str | None = None, kind: str | None = None, grade: int | None = None):
    items = [summary(p) for p in load_all().values()
             if (not subject or p["subject"] == subject) and (not kind or p["kind"] == kind)
             and (grade is None or p["grade"] == grade)]
    items.sort(key=lambda s: (s["subject"], s["kind"] != "forecast", -s["grade"], s["term"] or 0))
    return {"disclaimer": DISCLAIMER, "items": items}


@router.get("/{pid}")
def get_paper(pid: str):
    return {"disclaimer": DISCLAIMER, **public(_paper(pid))}


class GradeIn(BaseModel):
    answers: dict[str, int | str | None] = {}


@router.post("/{pid}/grade")
def grade(pid: str, body: GradeIn, user: User = Depends(current_user)):
    """Grades Paper I multiple-choice items; short items are returned with their model answers for self-marking."""
    p = _paper(pid)
    score = max_score = 0
    results = []
    for q in p["paper1"]["questions"]:
        a = body.answers.get(str(q["no"]))
        if q["type"] == "mcq":
            ok = isinstance(a, int) and not isinstance(a, bool) and a == q["answer_index"]
            max_score += q["marks"]
            score += q["marks"] if ok else 0
            results.append({"no": q["no"], "type": "mcq", "correct": ok, "answer_index": q["answer_index"],
                            "explanation": q.get("explanation", ""), "marks": q["marks"]})
        else:
            results.append({"no": q["no"], "type": "short", "your_answer": a, "model_answer": q["model_answer"],
                            "explanation": q.get("explanation", ""), "marks": q["marks"]})
    return {"score": score, "max_score": max_score, "percentage": round(100 * score / max_score, 1) if max_score else 0,
            "note": "Score counts multiple-choice items only; mark the short items yourself against the model answers.",
            "results": results}


@router.get("/{pid}/marking-scheme/{qno}")
def marking_scheme(pid: str, qno: int, user: User = Depends(current_user)):
    p = _paper(pid)
    q = next((x for x in p["paper2"]["questions"] if x["no"] == qno), None)
    if not q:
        raise HTTPException(404, "Question not found")
    return {"no": q["no"], "parts": [{"label": x["label"], "marks": x["marks"], "model_answer": x["model_answer"]} for x in q["parts"]]}
