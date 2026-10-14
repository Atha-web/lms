import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Answer, Assessment, Attempt, Concept, PastPaperLink, Question, ProgressEvent, Subject, User
from ..security import learner
from ..services import accounting, gamification as gm, learning, review

router = APIRouter(prefix="/api", tags=["assessments"])


def public_question(q: Question) -> dict:
    """Never leak answers/explanations before submission."""
    c = dict(q.content_json)
    for k in ("answer", "answers", "explanation", "model_answer", "tolerance"):
        c.pop(k, None)
    return {"id": q.id, "type": q.question_type, "marks": q.marks, **c}


def grade(q: Question, submitted) -> tuple[bool, float, str]:
    c, t = q.content_json, q.question_type
    if t in ("mcq", "true_false"):
        ok = submitted == c["answer"]
    elif t == "numeric":
        ok = accounting.check_answer(submitted, c["answer"], c.get("tolerance", 0.01))
    elif t == "fill_blank":
        accepted = {a.strip().lower() for a in c.get("answers", [])}
        ok = str(submitted).strip().lower() in accepted
    elif t == "structured":  # no auto-mark in MVP: show the model answer for self-comparison
        return False, 0.0, "Compare with the model answer: " + c.get("model_answer", "")
    else:
        ok = False
    return ok, float(q.marks) if ok else 0.0, c.get("explanation", "")


@router.get("/assessments")
def list_assessments(subject: str | None = None, type: str | None = None, year: int | None = None,
                     user: User = Depends(learner), db: Session = Depends(get_db)):
    q = db.query(Assessment)
    if subject:
        s = db.query(Subject).filter_by(slug=subject).first()
        q = q.filter(Assessment.subject_id == (s.id if s else -1))
    if type:
        q = q.filter_by(assessment_type=type)
    if year:
        q = q.filter_by(year=year)
    return [{"id": a.id, "title": a.title, "type": a.assessment_type, "year": a.year,
             "time_limit_minutes": a.time_limit_minutes, "question_count": len(a.question_ids)}
            for a in q.order_by(Assessment.year.desc().nullslast()).all()]


class StartIn(BaseModel):
    timed: bool = True


@router.post("/assessments/{assessment_id}/start")
def start(assessment_id: int, body: StartIn = StartIn(), user: User = Depends(learner),
          db: Session = Depends(get_db)):
    a = db.get(Assessment, assessment_id)
    if not a:
        raise HTTPException(404, "Assessment not found")
    attempt = Attempt(user_id=user.id, assessment_id=a.id, max_score=0)
    db.add(attempt)
    db.commit()
    questions = [db.get(Question, qid) for qid in a.question_ids]
    return {"attempt_id": attempt.id, "title": a.title,
            "deadline": (attempt.started_at + timedelta(minutes=a.time_limit_minutes)).isoformat()
            if body.timed and a.time_limit_minutes else None,
            "questions": [public_question(q) for q in questions if q]}


class SubmitIn(BaseModel):
    answers: dict[int, object]  # question_id -> answer


@router.post("/attempts/{attempt_id}/submit")
def submit(attempt_id: int, body: SubmitIn, user: User = Depends(learner), db: Session = Depends(get_db)):
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(404, "Attempt not found")
    if attempt.completed_at:
        raise HTTPException(409, "Attempt already submitted")
    a = db.get(Assessment, attempt.assessment_id)
    now = datetime.now(timezone.utc)
    started = attempt.started_at if attempt.started_at.tzinfo else attempt.started_at.replace(tzinfo=timezone.utc)
    late = bool(a.time_limit_minutes and now > started + timedelta(minutes=a.time_limit_minutes + 1))
    total = got = 0.0
    results = []
    for qid in a.question_ids:
        q = db.get(Question, qid)
        submitted = body.answers.get(qid)
        total += q.marks
        if submitted is None:
            ok, marks, fb = False, 0.0, "Not answered. " + q.content_json.get("explanation", "")
        else:
            ok, marks, fb = grade(q, submitted)
        marks = 0.0 if late else marks
        got += marks
        db.add(Answer(attempt_id=attempt.id, question_id=qid, answer_json={"value": submitted},
                      is_correct=ok and not late, marks_awarded=marks, feedback=fb))
        if q.concept_id and submitted is not None and q.question_type != "structured":
            learning.record_attempt(db, user.id, q.concept_id, ok)
        your, correct = review.shown_answers(q.question_type, q.content_json, submitted)
        item = {"question_id": qid, "correct": ok and not late, "marks": marks, "max_marks": q.marks, "feedback": fb,
                "question": q.content_json.get("text", ""), "type": q.question_type, "topic": q.topic,
                "your_answer": your, "correct_answer": correct}
        if not ok:
            concept = db.get(Concept, q.concept_id) if q.concept_id else None
            item["review"] = review.build(q.question_type, q.content_json, submitted, q.topic, concept.name if concept else None)
        results.append(item)
    attempt.score, attempt.max_score, attempt.completed_at = got, total, now
    pct = 100 * got / total if total else 0
    db.add(ProgressEvent(user_id=user.id, event_type="quiz_attempt", score=pct,
                         meta={"assessment_id": a.id, "type": a.assessment_type}))
    xp = gm.award_xp(db, user.id, gm.quiz_xp(pct), "assessment")
    gm.touch_streak(db, user.id)
    badges = []
    if pct >= 90 and (b := gm.award_badge(db, user.id, "quiz_ace")):
        badges.append(b.code)
    if a.assessment_type in ("past_paper", "mock") and (b := gm.award_badge(db, user.id, "paper_finisher")):
        badges.append(b.code)
    db.commit()
    return {"score": got, "max_score": total, "percentage": round(pct, 1), "late": late, "xp_awarded": xp,
            "new_badges": badges, "results": results}


class QuizIn(BaseModel):
    subject_slug: str
    count: int = 5
    types: list[str] | None = None
    topic_id: int | None = None


@router.post("/quizzes/generate")
def generate_quiz(body: QuizIn, user: User = Depends(learner), db: Session = Depends(get_db)):
    """Assembles a quiz from the question bank, preferring concepts where the student is weakest."""
    subject = db.query(Subject).filter_by(slug=body.subject_slug).first()
    if not subject:
        raise HTTPException(404, "Subject not found")
    q = db.query(Question).filter(Question.subject_id == subject.id)
    if body.types:
        q = q.filter(Question.question_type.in_(body.types))
    pool = q.filter(Question.question_type != "structured").all()
    if not pool:
        raise HTTPException(404, "No questions available")
    from ..models import ConceptMastery
    mastery = {m.concept_id: m.mastery_level for m in db.query(ConceptMastery).filter_by(user_id=user.id)}
    rng = random.Random()
    seen = {qid for (qid,) in db.query(Answer.question_id).join(Attempt, Attempt.id == Answer.attempt_id)
            .filter(Attempt.user_id == user.id)}
    # unseen questions first, then concept-linked ones (they feed mastery tracking) and weakest concepts, plus some
    # randomness so quizzes do not repeat
    pool.sort(key=lambda x: (x.id in seen) * 1.0 + mastery.get(x.concept_id, 0.3) + rng.random() * 0.5 - (0.6 if x.concept_id else 0))
    chosen = pool[:max(1, min(body.count, 20))]
    a = Assessment(title=f"{subject.name} quiz", subject_id=subject.id, assessment_type="quiz",
                   question_ids=[c.id for c in chosen])
    db.add(a)
    db.flush()
    attempt = Attempt(user_id=user.id, assessment_id=a.id)
    db.add(attempt)
    db.commit()
    return {"attempt_id": attempt.id, "questions": [public_question(c) for c in chosen]}


@router.post("/mock-exams")
def create_mock(subject_slug: str, user: User = Depends(learner), db: Session = Depends(get_db)):
    """Paper I mock: A/L = up to 50 MCQs in 2h; O/L = up to 40 MCQs in 1h. Uses as many MCQs as the bank holds."""
    subject = db.query(Subject).filter_by(slug=subject_slug).first()
    if not subject:
        raise HTTPException(404, "Subject not found")
    limit, minutes = (40, 60) if subject_slug.startswith("ol-") else (50, 120)
    qs = db.query(Question).filter(Question.subject_id == subject.id, Question.question_type == "mcq").all()
    random.shuffle(qs)
    qs = qs[:limit]
    a = Assessment(title=f"{subject.name} mock Paper I", subject_id=subject.id, assessment_type="mock",
                   time_limit_minutes=minutes, question_ids=[q.id for q in qs])
    db.add(a)
    db.commit()
    return {"assessment_id": a.id, "question_count": len(qs), "time_limit_minutes": minutes}


PAPER_DIR = Path(__file__).resolve().parent.parent.parent / "storage" / "past_papers"


def _stored_files() -> dict[str, list[dict]]:
    """Catalog page url -> downloaded files (see scripts/download_past_papers.py). Empty if nothing was downloaded."""
    try:
        manifest = json.loads((PAPER_DIR / "manifest.json").read_text())
    except (OSError, ValueError):
        return {}
    out: dict[str, list[dict]] = {}
    for name, page_url in manifest.items():
        if (PAPER_DIR / name).is_file():
            out.setdefault(page_url, []).append({"medium": name.rsplit("-", 1)[1].removesuffix(".pdf"),
                                                 "url": f"/api/past-papers/files/{name}"})
    return out


@router.get("/past-papers")
def past_paper_links(subject: str | None = None, level: str | None = None, year: int | None = None,
                     kind: str | None = None, db: Session = Depends(get_db)):
    """Past-paper catalog. `files` lists locally stored PDFs per medium; `url` is the original listing page."""
    q = db.query(PastPaperLink)
    for col, val in ((PastPaperLink.subject_slug, subject), (PastPaperLink.level, level),
                     (PastPaperLink.year, year), (PastPaperLink.kind, kind)):
        if val is not None:
            q = q.filter(col == val)
    stored = _stored_files()
    return {"notice": "Copyright belongs to the Department of Examinations (papers) and the National Institute of "
                      "Education / Educational Publications Department (guides, textbooks). Provided for study use.",
            "items": [{"subject": r.subject_slug, "level": r.level, "year": r.year, "kind": r.kind,
                       "title": r.title, "url": r.url, "media": [m for m in r.media.split(",") if m],
                       "files": sorted(stored.get(r.url, []), key=lambda f: f["medium"]), "source": r.source}
                      for r in q.order_by(PastPaperLink.year.desc(), PastPaperLink.kind).all()]}


@router.get("/past-papers/files/{name}")
def past_paper_file(name: str):
    path = PAPER_DIR / name
    if "/" in name or "\\" in name or not name.endswith(".pdf") or not path.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(path, media_type="application/pdf", filename=name)
