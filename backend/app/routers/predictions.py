"""Exam-topic forecasts and 'predicted practice' sets built from the past-paper trend analysis."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Assessment, Attempt, Question, Subject, TopicForecast, User
from ..predictions import PREDICTED_SOURCE, load_meta
from ..security import current_user
from .assessments import public_question

router = APIRouter(prefix="/api/predictions", tags=["predictions"])

DISCLAIMER = ("Statistical forecast from past-paper topic frequencies, not inside knowledge of the exam. "
              "Practice questions are original and are not real exam questions.")


def _subject(db: Session, slug: str) -> Subject:
    s = db.query(Subject).filter_by(slug=slug).first()
    if not s:
        raise HTTPException(404, "Subject not found")
    return s


@router.get("/{slug}")
def forecast(slug: str, db: Session = Depends(get_db)):
    s = _subject(db, slug)
    info = load_meta()["subjects"].get(slug)
    if not info:
        raise HTTPException(404, "No forecast for this subject")
    counts = dict(db.query(Question.topic, func.count()).filter_by(subject_id=s.id, source=PREDICTED_SOURCE)
                  .group_by(Question.topic).all())
    rows = db.query(TopicForecast).filter_by(subject_slug=slug) \
        .order_by(TopicForecast.paper2_likelihood.desc(), TopicForecast.paper1_expected.desc()).all()
    return {"subject": slug, "disclaimer": DISCLAIMER, "method": load_meta()["method"],
            "years_analysed": info["years_analysed"], "backtest": info["backtest"],
            "recent_paper2_structure": info["recent_paper2_structure"],
            "topics": [{"topic": r.topic, "paper2_likelihood": r.paper2_likelihood,
                        "paper1_expected_questions": r.paper1_expected, "trend": r.trend, "band": r.band,
                        "last_in_paper2": r.last_in_paper2, "practice_questions": counts.get(r.topic, 0)}
                       for r in rows]}


class PracticeIn(BaseModel):
    topic: str | None = None  # default: the most likely topics
    count: int = Field(10, ge=1, le=30)


@router.post("/{slug}/practice")
def practice(slug: str, body: PracticeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Auto-gradable predicted questions (MCQ, numeric, true/false, fill-in). Submit via /api/attempts/{id}/submit."""
    s = _subject(db, slug)
    q = db.query(Question).filter(Question.subject_id == s.id, Question.source == PREDICTED_SOURCE,
                                  Question.question_type != "structured")
    if body.topic:
        q = q.filter(Question.topic == body.topic)
    pool = q.all()
    if not pool:
        raise HTTPException(404, "No predicted questions for that topic")
    likelihood = {f.topic: f.paper2_likelihood + f.paper1_expected / 10
                  for f in db.query(TopicForecast).filter_by(subject_slug=slug)}
    import random
    pool.sort(key=lambda x: -(likelihood.get(x.topic, 0) + random.random() * 0.4))
    chosen = pool[:body.count]
    a = Assessment(title=f"{s.name} predicted practice", subject_id=s.id, assessment_type="predicted",
                   question_ids=[c.id for c in chosen])
    db.add(a)
    db.flush()
    attempt = Attempt(user_id=user.id, assessment_id=a.id)
    db.add(attempt)
    db.commit()
    return {"attempt_id": attempt.id, "disclaimer": DISCLAIMER,
            "questions": [{**public_question(c), "topic": c.topic} for c in chosen]}


@router.get("/{slug}/structured")
def structured(slug: str, topic: str | None = None, db: Session = Depends(get_db)):
    """Structured (Paper II style) predicted questions. Model answers are fetched separately to encourage a first attempt."""
    s = _subject(db, slug)
    q = db.query(Question).filter_by(subject_id=s.id, source=PREDICTED_SOURCE, question_type="structured")
    if topic:
        q = q.filter_by(topic=topic)
    return [{"id": c.id, "topic": c.topic, "marks": c.marks, "text": c.content_json["text"]} for c in q.all()]


@router.get("/structured/{question_id}/model-answer")
def model_answer(question_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = db.get(Question, question_id)
    if not c or c.source != PREDICTED_SOURCE or c.question_type != "structured":
        raise HTTPException(404, "Question not found")
    return {"model_answer": c.content_json["model_answer"]}


syllabus_router = APIRouter(prefix="/api/syllabus", tags=["syllabus"])


@syllabus_router.get("/{slug}")
def syllabus(slug: str):
    """Competency / competency-level structure with allotted periods, read from the NIE teacher guides.
    Structure only (titles and period counts). Some period counts are unverified; see `notes`."""
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).parent.parent / "data" / "syllabus.json").read_text(encoding="utf-8"))
    if slug not in data or slug == "notes":
        raise HTTPException(404, "Unknown subject")
    return {"subject": slug, "grades": data[slug], "notes": data.get("notes", "")}
