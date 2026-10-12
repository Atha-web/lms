"""Parent and teacher dashboards, notification outbox and admin content tools."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import (Notification, ProgressEvent, Question, Role, Streak, User, Lesson)
from ..security import current_user, require_roles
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


def at_risk(summary: dict) -> bool:
    return summary["lessons_completed"] == 0 or (summary["avg_score"] is not None and summary["avg_score"] < 40)


# ---------------- parent ----------------
@router.get("/parent/children")
def children(user: User = Depends(require_roles(Role.parent)), db: Session = Depends(get_db)):
    return [student_summary(db, c) for c in db.query(User).filter_by(parent_id=user.id)]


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
@router.get("/teacher/class")
def teacher_class(user: User = Depends(require_roles(Role.teacher, Role.school_admin)),
                  db: Session = Depends(get_db)):
    if not user.school_id:
        raise HTTPException(400, "Teacher is not attached to a school")
    students = db.query(User).filter_by(school_id=user.school_id, role="student").all()
    rows = [student_summary(db, s) for s in students]
    for r in rows:
        r["at_risk"] = at_risk(r)
    return {"students": rows, "at_risk_count": sum(r["at_risk"] for r in rows)}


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
    q = Question(**body.model_dump())
    db.add(q)
    db.commit()
    return {"id": q.id}
