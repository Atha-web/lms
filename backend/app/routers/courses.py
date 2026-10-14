from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import (Concept, ConceptMastery, Enrollment, Lesson, Module, ProgressEvent, Subject, Topic, User)
from ..curriculum import name_for
from ..security import learner
from ..services import gamification as gm
from ..services import learning

router = APIRouter(prefix="/api", tags=["courses"])


def _localized(content: dict, lang: str) -> str:
    return content.get(lang) or content.get("en") or ""


@router.get("/subjects")
def subjects(db: Session = Depends(get_db)):
    return [{"id": s.id, "name": s.name, "slug": s.slug} for s in db.query(Subject).all()]


@router.get("/subjects/{slug}/modules")
def modules(slug: str, grade: str | None = None, lang: str = "en", db: Session = Depends(get_db)):
    """Modules with their topics. Topics that have no lesson yet are left out, so learners never open an empty topic."""
    subject = db.query(Subject).filter_by(slug=slug).first()
    if not subject:
        raise HTTPException(404, "Subject not found")
    q = db.query(Module).filter_by(subject_id=subject.id)
    if grade:
        q = q.filter_by(grade=grade)
    with_lessons = {tid for (tid,) in db.query(Lesson.topic_id).distinct()}
    out = []
    for m in q.order_by(Module.order).all():
        topics = [t for t in m.topics if t.id in with_lessons]
        if topics:
            out.append({"id": m.id, "name": name_for(lang, m.name), "order": m.order, "grade": m.grade,
                        "syllabus_code": m.syllabus_code,
                        "topics": [{"id": t.id, "name": name_for(lang, t.name), "difficulty_level": t.difficulty_level}
                                   for t in topics]})
    return out


def _lesson_name(l: Lesson, lang: str) -> str:
    return l.content_json.get(f"name_{lang}") or l.name


def _done_ids(db: Session, user: User) -> set[int]:
    """Lessons this learner has completed (the progress log is append-only, so repeats are harmless)."""
    return {lid for (lid,) in db.query(ProgressEvent.lesson_id).filter_by(user_id=user.id, event_type="lesson_completed")
            if lid}


@router.get("/topics/{topic_id}")
def topic(topic_id: int, user: User = Depends(learner), db: Session = Depends(get_db)):
    t = db.get(Topic, topic_id)
    if not t:
        raise HTTPException(404, "Topic not found")
    done = _done_ids(db, user)
    return {"id": t.id, "name": name_for(user.language, t.name),
            "lessons": [{"id": l.id, "name": _lesson_name(l, user.language), "content_type": l.content_type,
                         "duration_minutes": l.duration_minutes, "completed": l.id in done} for l in t.lessons],
            "concepts": [{"id": c.id, "name": c.name} for c in t.concepts]}


@router.get("/subjects/{slug}/progress")
def subject_progress(slug: str, user: User = Depends(learner), db: Session = Depends(get_db)):
    """Per topic: how many lessons there are and how many this learner has completed."""
    subject = db.query(Subject).filter_by(slug=slug).first()
    if not subject:
        raise HTTPException(404, "Subject not found")
    done = _done_ids(db, user)
    out: dict[int, dict] = {}
    for lid, tid in db.query(Lesson.id, Lesson.topic_id).join(Topic).join(Module).filter(Module.subject_id == subject.id):
        row = out.setdefault(tid, {"total": 0, "done": 0})
        row["total"] += 1
        row["done"] += lid in done
    return out


def _next_lesson(db: Session, l: Lesson, lang: str) -> dict | None:
    """The lesson after this one in the subject's teaching order (module, topic, lesson)."""
    t = db.get(Topic, l.topic_id)
    m = db.get(Module, t.module_id)
    rows = db.query(Lesson).join(Topic).join(Module).filter(Module.subject_id == m.subject_id)         .order_by(Module.order, Module.id, Topic.order, Topic.id, Lesson.order, Lesson.id).all()
    ids = [r.id for r in rows]
    i = ids.index(l.id)
    return {"id": rows[i + 1].id, "name": _lesson_name(rows[i + 1], lang)} if i + 1 < len(rows) else None


@router.get("/lessons/{lesson_id}")
def lesson(lesson_id: int, user: User = Depends(learner), db: Session = Depends(get_db)):
    l = db.get(Lesson, lesson_id)
    if not l:
        raise HTTPException(404, "Lesson not found")
    return {"id": l.id, "name": _lesson_name(l, user.language), "content_type": l.content_type,
            "duration_minutes": l.duration_minutes, "body": _localized(l.content_json, user.language),
            "languages": sorted(k for k in l.content_json if k in ("en", "si", "ta")),
            "completed": l.id in _done_ids(db, user), "next": _next_lesson(db, l, user.language)}


class EnrollIn(BaseModel):
    subject_slug: str


@router.post("/enrollments")
def enroll(body: EnrollIn, user: User = Depends(learner), db: Session = Depends(get_db)):
    s = db.query(Subject).filter_by(slug=body.subject_slug).first()
    if not s:
        raise HTTPException(404, "Subject not found")
    if not db.query(Enrollment).filter_by(user_id=user.id, subject_id=s.id).first():
        db.add(Enrollment(user_id=user.id, subject_id=s.id))
        db.commit()
    return {"enrolled": True, "subject": s.slug}


@router.get("/enrollments")
def my_enrollments(user: User = Depends(learner), db: Session = Depends(get_db)):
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
def complete_lesson(lesson_id: int, body: CompleteIn, user: User = Depends(learner),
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
    subject_id = db.query(Module.subject_id).join(Topic, Topic.module_id == Module.id).join(Lesson, Lesson.topic_id == Topic.id)         .filter(Lesson.id == lesson_id).scalar()
    if subject_id and not db.query(Enrollment).filter_by(user_id=user.id, subject_id=subject_id).first():
        db.add(Enrollment(user_id=user.id, subject_id=subject_id))  # finishing a lesson joins its subject
    db.commit()
    return {"xp_awarded": xp, "streak": streak.current_streak, "new_badges": badges, "first_time": first}


# ---------------- knowledge graph / mastery ----------------
@router.get("/concepts/{concept_id}/prerequisites")
def prerequisites(concept_id: int, user: User = Depends(learner), db: Session = Depends(get_db)):
    if not db.get(Concept, concept_id):
        raise HTTPException(404, "Concept not found")
    unmet = {c.id for c in learning.unmet_prerequisites(db, user.id, concept_id)}
    chain = [db.get(Concept, i) for i in learning.prerequisite_chain(db, concept_id)]
    return [{"id": c.id, "name": c.name, "met": c.id not in unmet} for c in chain]


@router.get("/mastery")
def my_mastery(user: User = Depends(learner), db: Session = Depends(get_db)):
    rows = db.query(ConceptMastery, Concept).join(Concept, Concept.id == ConceptMastery.concept_id) \
        .filter(ConceptMastery.user_id == user.id).all()
    return [{"concept_id": c.id, "concept": c.name, "mastery": round(m.mastery_level, 3), "attempts": m.attempts,
             "next_action": learning.next_action(m.mastery_level),
             "gate_passed": learning.gate_passed(m)} for m, c in rows]
