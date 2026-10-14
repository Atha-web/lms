"""Parent and teacher dashboards, notification outbox and admin content tools."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import (Assessment, Attempt, Concept, ConceptMastery, Module, Notification, ProgressEvent, Question, Role, Streak,
                      Subject, Topic, User, Lesson)
from ..security import current_user, require_roles
from .courses import _lesson_name
from ..services import gamification as gm
from ..services import rag

router = APIRouter(prefix="/api", tags=["people"])


def student_summary(db: Session, student: User, days: int = 7) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    events = db.query(ProgressEvent).filter(ProgressEvent.user_id == student.id, ProgressEvent.created_at >= since)
    lessons = events.filter(ProgressEvent.event_type == "lesson_completed").count()
    quizzes = events.filter(ProgressEvent.event_type == "quiz_attempt")
    scores = [e.score for e in quizzes if e.score is not None]
    seconds = db.query(func.coalesce(func.sum(ProgressEvent.time_spent_seconds), 0)).filter(
        ProgressEvent.user_id == student.id, ProgressEvent.created_at >= since).scalar()
    s = db.get(Streak, student.id)
    return {"student_id": student.id, "name": student.name, "period_days": days, "lessons_completed": lessons,
            "quizzes_taken": len(scores), "avg_score": round(sum(scores) / len(scores), 1) if scores else None,
            "minutes_studied": round(seconds / 60), "streak": s.current_streak if s else 0,
            "xp": gm.total_xp(db, student.id)}


def at_risk_reasons(summary: dict) -> list[str]:
    reasons = []
    if summary["lessons_completed"] == 0:
        reasons.append("No lessons completed this week")
    if summary["avg_score"] is not None and summary["avg_score"] < 40:
        reasons.append(f"Average quiz score {summary['avg_score']}% is below 40%")
    return reasons


def at_risk_codes(summary: dict) -> list[str]:
    """Language-neutral reason codes so the UI can translate them: no_lessons | low_score."""
    codes = []
    if summary["lessons_completed"] == 0:
        codes.append("no_lessons")
    if summary["avg_score"] is not None and summary["avg_score"] < 40:
        codes.append("low_score")
    return codes


def at_risk(summary: dict) -> bool:
    return bool(at_risk_reasons(summary))


# ---------------- parent ----------------
LK = timezone(timedelta(hours=5, minutes=30))  # Sri Lanka time; there is no daylight saving


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def today_activity(db: Session, student: User, lang: str) -> dict:
    """The lessons the student finished and the quiz scores they got today (Sri Lanka time)."""
    now = datetime.now(LK)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    recent = datetime.now(timezone.utc) - timedelta(days=2)
    lessons, seen = [], set()
    events = db.query(ProgressEvent).filter(ProgressEvent.user_id == student.id, ProgressEvent.event_type == "lesson_completed",
                                            ProgressEvent.created_at >= recent).order_by(ProgressEvent.created_at).all()
    for e in events:
        at = _aware(e.created_at).astimezone(LK)
        if at < start or not e.lesson_id or e.lesson_id in seen:
            continue
        seen.add(e.lesson_id)
        lesson = db.get(Lesson, e.lesson_id)
        subject = db.query(Subject).join(Module, Module.subject_id == Subject.id).join(Topic, Topic.module_id == Module.id)             .filter(Topic.id == lesson.topic_id).first() if lesson else None
        if lesson:
            lessons.append({"name": _lesson_name(lesson, lang), "subject": subject.slug if subject else None, "at": at.strftime("%H:%M")})
    quizzes = []
    attempts = db.query(Attempt).filter(Attempt.user_id == student.id, Attempt.completed_at.isnot(None),
                                        Attempt.completed_at >= recent).order_by(Attempt.completed_at).all()
    for a in attempts:
        at = _aware(a.completed_at).astimezone(LK)
        if at < start:
            continue
        title = db.get(Assessment, a.assessment_id).title
        quizzes.append({"title": title, "score": a.score, "max_score": a.max_score,
                        "pct": round(100 * a.score / a.max_score) if a.max_score else 0, "at": at.strftime("%H:%M")})
    return {"date": start.date().isoformat(), "lessons": lessons, "quizzes": quizzes}


@router.get("/parent/children")
def children(user: User = Depends(require_roles(Role.parent)), db: Session = Depends(get_db)):
    return [{**student_summary(db, c), "today": today_activity(db, c, user.language)}
            for c in db.query(User).filter_by(parent_id=user.id)]


@router.post("/parent/weekly-summaries")
def queue_weekly_summaries(user: User = Depends(require_roles(Role.admin)), db: Session = Depends(get_db)):
    """Run weekly (cron). Writes SMS + push to the notification outbox; a worker delivers via the gateway."""
    n = 0
    for student in db.query(User).filter(User.role == "student", User.parent_id.isnot(None)):
        s = student_summary(db, student)
        body = (f"{student.name}: {s['lessons_completed']} lessons, {s['quizzes_taken']} quizzes"
                f"{'' if s['avg_score'] is None else f', avg {s['avg_score']}%'}, {s['minutes_studied']} min "
                f"this week. Streak: {s['streak']} days.")
        for channel in ("sms", "push"):
            db.add(Notification(user_id=student.parent_id, channel=channel, title="Weekly progress", body=body))
            n += 1
    db.commit()
    return {"queued": n}


@router.get("/notifications")
def my_notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter_by(user_id=user.id).order_by(Notification.id.desc()).limit(50).all()
    return [{"id": n.id, "channel": n.channel, "title": n.title, "body": n.body,
             "created_at": n.created_at.isoformat()} for n in rows]


# ---------------- teacher ----------------
def _school_students(db: Session, user: User) -> list[User]:
    if not user.school_id:
        raise HTTPException(400, "Teacher is not attached to a school")
    return db.query(User).filter_by(school_id=user.school_id, role="student").order_by(User.name).all()


@router.get("/teacher/class")
def teacher_class(user: User = Depends(require_roles(Role.teacher, Role.school_admin)),
                  db: Session = Depends(get_db)):
    students = _school_students(db, user)
    rows = []
    for st in students:
        r = student_summary(db, st)
        r["reasons"] = at_risk_reasons(r)
        r["reason_codes"] = at_risk_codes(r)
        r["at_risk"] = bool(r["reasons"])
        last = db.query(func.max(ProgressEvent.created_at)).filter(ProgressEvent.user_id == st.id).scalar()
        r["last_active"] = last.isoformat() if last else None
        r["grade"] = st.grade
        r["mastery_avg"] = db.query(func.avg(ConceptMastery.mastery_level)).filter_by(user_id=st.id).scalar()
        r["mastery_avg"] = round(100 * r["mastery_avg"]) if r["mastery_avg"] is not None else None
        rows.append(r)
    scored = [r["avg_score"] for r in rows if r["avg_score"] is not None]
    summary = {"students": len(rows), "active_this_week": sum(1 for r in rows if r["lessons_completed"] or r["quizzes_taken"]),
               "lessons_completed": sum(r["lessons_completed"] for r in rows), "quizzes_taken": sum(r["quizzes_taken"] for r in rows),
               "avg_score": round(sum(scored) / len(scored), 1) if scored else None,
               "minutes_studied": sum(r["minutes_studied"] for r in rows)}
    return {"summary": summary, "students": rows, "at_risk_count": sum(r["at_risk"] for r in rows)}


@router.get("/teacher/concept-mastery")
def class_concept_mastery(user: User = Depends(require_roles(Role.teacher, Role.school_admin)),
                          db: Session = Depends(get_db)):
    """Class-average mastery per concept, weakest first, to show what to re-teach."""
    ids = [s.id for s in _school_students(db, user)]
    if not ids:
        return []
    rows = (db.query(Concept.id, Concept.name, Topic.name, func.avg(ConceptMastery.mastery_level), func.count(ConceptMastery.id))
            .join(Topic, Concept.topic_id == Topic.id)
            .join(ConceptMastery, ConceptMastery.concept_id == Concept.id)
            .filter(ConceptMastery.user_id.in_(ids))
            .group_by(Concept.id, Concept.name, Topic.name)
            .order_by(func.avg(ConceptMastery.mastery_level)).all())
    return [{"concept_id": i, "concept": c, "topic": t, "avg_mastery": round(100 * m), "students": n} for i, c, t, m, n in rows]


@router.get("/teacher/student/{student_id}")
def teacher_student(student_id: int, user: User = Depends(require_roles(Role.teacher, Role.school_admin)),
                    db: Session = Depends(get_db)):
    st = db.get(User, student_id)
    if not user.school_id or not st or st.role != "student" or st.school_id != user.school_id:
        raise HTTPException(404, "Student not found in your school")
    week = student_summary(db, st)
    mastery = (db.query(Concept.name, ConceptMastery.mastery_level, ConceptMastery.attempts)
               .join(ConceptMastery, ConceptMastery.concept_id == Concept.id)
               .filter(ConceptMastery.user_id == st.id)
               .order_by(ConceptMastery.mastery_level).all())
    return {"student": {"id": st.id, "name": st.name, "grade": st.grade, "language": st.language}, "this_week": week,
            "reasons": at_risk_reasons(week), "reason_codes": at_risk_codes(week),
            "mastery": [{"concept": n, "mastery": round(100 * m), "attempts": a} for n, m, a in mastery]}


@router.get("/teacher/content-analytics")
def content_analytics(user: User = Depends(require_roles(Role.teacher, Role.school_admin)),
                      db: Session = Depends(get_db)):
    rows = db.query(Lesson.id, Lesson.name, func.count(ProgressEvent.id)).outerjoin(
        ProgressEvent, (ProgressEvent.lesson_id == Lesson.id) & (ProgressEvent.event_type == "lesson_completed")) \
        .group_by(Lesson.id).order_by(func.count(ProgressEvent.id).desc()).all()
    return [{"lesson_id": i, "name": n, "completions": c} for i, n, c in rows]


# ---------------- admin content tools ----------------
class ChunkIn(BaseModel):
    subject_slug: str
    grade: str
    topic: str
    text: str
    chapter_number: int | None = None
    content_type: str = "theory"
    source: str = "textbook"
    syllabus_reference: str | None = None


@router.post("/admin/chunks")
def add_chunk(body: ChunkIn, user: User = Depends(require_roles(Role.admin)), db: Session = Depends(get_db)):
    if not db.query(Subject).filter_by(slug=body.subject_slug).first() and body.subject_slug != "ol-business-accounting":
        raise HTTPException(404, "Subject not found")
    if body.grade not in ("OL", "12", "13") or not body.text.strip() or not body.topic.strip():
        raise HTTPException(422, "grade must be OL, 12 or 13, and topic and text must not be empty")
    c = rag.index_chunk(db, **body.model_dump())
    db.commit()
    return {"id": c.id}


class QuestionIn(BaseModel):
    subject_id: int
    question_type: str
    content_json: dict
    concept_id: int | None = None
    difficulty: int = 2
    marks: int = 2
    source: str = "seed"
    paper_year: int | None = None


@router.post("/admin/questions")
def add_question(body: QuestionIn, user: User = Depends(require_roles(Role.admin)), db: Session = Depends(get_db)):
    if not db.get(Subject, body.subject_id):
        raise HTTPException(404, "Subject not found")
    if body.question_type not in ("mcq", "true_false", "numeric", "fill_blank", "structured"):
        raise HTTPException(422, "Unknown question_type")
    q = Question(**body.model_dump())
    db.add(q)
    db.commit()
    return {"id": q.id}
