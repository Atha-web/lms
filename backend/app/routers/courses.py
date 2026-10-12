from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import (Concept, ConceptMastery, Enrollment, Lesson, Module, ProgressEvent, Subject, Topic, User)
from ..security import current_user
from ..services import gamification as gm
from ..services import learning

router = APIRouter(prefix="/api", tags=["courses"])


def _localized(content: dict, lang: str) -> str:
    return content.get(lang) or content.get("en") or ""


@router.get("/subjects")
def subjects(db: Session = Depends(get_db)):
    return [{"id": s.id, "name": s.name, "slug": s.slug} for s in db.query(Subject).all()]


@router.get("/subjects/{slug}/modules")
def modules(slug: str, grade: str | None = None, db: Session = Depends(get_db)):
    subject = db.query(Subject).filter_by(slug=slug).first()
    if not subject:
        raise HTTPException(404, "Subject not found")
    q = db.query(Module).filter_by(subject_id=subject.id)
    if grade:
        q = q.filter_by(grade=grade)
    return [{"id": m.id, "name": m.name, "order": m.order, "grade": m.grade, "syllabus_code": m.syllabus_code,
             "topics": [{"id": t.id, "name": t.name, "difficulty_level": t.difficulty_level} for t in m.topics]}
            for m in q.order_by(Module.order).all()]


@router.get("/topics/{topic_id}")
def topic(topic_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = db.get(Topic, topic_id)
    if not t:
        raise HTTPException(404, "Topic not found")
    return {"id": t.id, "name": t.name,
            "lessons": [{"id": l.id, "name": l.name, "content_type": l.content_type,
                         "duration_minutes": l.duration_minutes} for l in t.lessons],
            "concepts": [{"id": c.id, "name": c.name} for c in t.concepts]}


@router.get("/lessons/{lesson_id}")
def lesson(lesson_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    l = db.get(Lesson, lesson_id)
    if not l:
        raise HTTPException(404, "Lesson not found")
    return {"id": l.id, "name": l.name, "content_type": l.content_type, "duration_minutes": l.duration_minutes,
            "body": _localized(l.content_json, user.language), "languages": sorted(l.content_json)}


class EnrollIn(BaseModel):
    subject_slug: str


@router.post("/enrollments")
def enroll(body: EnrollIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.query(Subject).filter_by(slug=body.subject_slug).first()
    if not s:
        raise HTTPException(404, "Subject not found")
    if not db.query(Enrollment).filter_by(user_id=user.id, subject_id=s.id).first():
        db.add(Enrollment(user_id=user.id, subject_id=s.id))
        db.commit()
    return {"enrolled": True, "subject": s.slug}


@router.get("/enrollments")
def my_enrollments(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Enrollment, Subject).join(Subject, Subject.id == Enrollment.subject_id) \
        .filter(Enrollment.user_id == user.id).all()
    out = []
    for e, s in rows:
        total = db.query(Lesson).join(Topic).join(Module).filter(Module.subject_id == s.id).count()
        done_ids = {ev.lesson_id for ev in db.query(ProgressEvent).filter_by(user_id=user.id,
                    event_type="lesson_completed") if ev.lesson_id}
        subj_done = db.query(Lesson).join(Topic).join(Module).filter(
            Module.subject_id == s.id, Lesson.id.in_(done_ids or [0])).count()
        out.append({"subject": s.slug, "name": s.name, "lessons_total": total, "lessons_completed": subj_done,
                    "progress_pct": round(100 * subj_done / total) if total else 0})
    return out


class CompleteIn(BaseModel):
    time_spent_seconds: int = 0


@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(lesson_id: int, body: CompleteIn, user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    if not db.get(Lesson, lesson_id):
        raise HTTPException(404, "Lesson not found")
    first = not db.query(ProgressEvent).filter_by(user_id=user.id, lesson_id=lesson_id,
                                                  event_type="lesson_completed").first()
    db.add(ProgressEvent(user_id=user.id, lesson_id=lesson_id, event_type="lesson_completed",
                         time_spent_seconds=max(0, min(body.time_spent_seconds, 4 * 3600))))
    xp = gm.award_xp(db, user.id, 10, "lesson_completed") if first else 0  # no XP farming by repeats
    streak = gm.touch_streak(db, user.id)
    badges = []
    if first and (b := gm.award_badge(db, user.id, "first_lesson")):
        badges.append(b.code)
    db.commit()
    return {"xp_awarded": xp, "streak": streak.current_streak, "new_badges": badges}


# ---------------- knowledge graph / mastery ----------------
@router.get("/concepts/{concept_id}/prerequisites")
def prerequisites(concept_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Concept, concept_id):
        raise HTTPException(404, "Concept not found")
    unmet = {c.id for c in learning.unmet_prerequisites(db, user.id, concept_id)}
    chain = [db.get(Concept, i) for i in learning.prerequisite_chain(db, concept_id)]
    return [{"id": c.id, "name": c.name, "met": c.id not in unmet} for c in chain]


@router.get("/mastery")
def my_mastery(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(ConceptMastery, Concept).join(Concept, Concept.id == ConceptMastery.concept_id) \
        .filter(ConceptMastery.user_id == user.id).all()
    return [{"concept_id": c.id, "concept": c.name, "mastery": round(m.mastery_level, 3), "attempts": m.attempts,
             "next_action": learning.next_action(m.mastery_level),
             "gate_passed": learning.gate_passed(m)} for m, c in rows]
