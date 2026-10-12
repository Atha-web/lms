"""Gamification stats, leaderboards, spaced-repetition flashcards, forum and the AI tutor chat."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import (Badge, ChatMessage, ChatSession, Concept, ForumPost, ReviewCard, Streak, Subject, User,
                      UserBadge)
from ..security import current_user
from ..services import gamification as gm
from ..services import learning, tutor

router = APIRouter(prefix="/api", tags=["engagement"])


@router.get("/me/stats")
def stats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    xp = gm.total_xp(db, user.id)
    s = db.get(Streak, user.id)
    badges = db.query(Badge).join(UserBadge, UserBadge.badge_id == Badge.id).filter(UserBadge.user_id == user.id).all()
    return {"xp": xp, **gm.level_for(xp), "streak": s.current_streak if s else 0,
            "longest_streak": s.longest_streak if s else 0,
            "badges": [{"code": b.code, "name": b.name, "icon": b.icon} for b in badges]}


@router.get("/leaderboard")
def leaderboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.private_mode:
        return {"private_mode": True, "entries": []}
    return {"private_mode": False, "entries": gm.leaderboard(db, user)}


# ---------------- spaced repetition ----------------
class CardIn(BaseModel):
    front: str = Field(min_length=1)
    back: str = Field(min_length=1)
    concept_id: int | None = None


@router.post("/cards")
def create_card(body: CardIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    card = ReviewCard(user_id=user.id, front_content=body.front, back_content=body.back, concept_id=body.concept_id)
    db.add(card)
    db.commit()
    return {"id": card.id}


@router.post("/cards/from-concepts")
def cards_from_concepts(topic_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    made = 0
    for c in db.query(Concept).filter_by(topic_id=topic_id):
        if c.description and not db.query(ReviewCard).filter_by(user_id=user.id, concept_id=c.id).first():
            db.add(ReviewCard(user_id=user.id, concept_id=c.id, front_content=f"Define: {c.name}",
                              back_content=c.description))
            made += 1
    db.commit()
    return {"created": made}


@router.get("/cards/due")
def due_cards(user: User = Depends(current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    cards = db.query(ReviewCard).filter(ReviewCard.user_id == user.id, ReviewCard.next_review_at <= now) \
        .order_by(ReviewCard.next_review_at).limit(50).all()
    return [{"id": c.id, "front": c.front_content, "back": c.back_content} for c in cards]


class ReviewIn(BaseModel):
    quality: int = Field(ge=0, le=5)


@router.post("/cards/{card_id}/review")
def review_card(card_id: int, body: ReviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    card = db.get(ReviewCard, card_id)
    if not card or card.user_id != user.id:
        raise HTTPException(404, "Card not found")
    learning.sm2(card, body.quality)
    gm.touch_streak(db, user.id)
    db.commit()
    return {"next_review_at": card.next_review_at.isoformat(), "interval_days": card.interval_days,
            "ease_factor": round(card.ease_factor, 2)}


# ---------------- forum ----------------
class PostIn(BaseModel):
    title: str | None = Field(None, max_length=200)
    body: str = Field(min_length=1, max_length=5000)
    parent_post_id: int | None = None


@router.get("/forum/{slug}")
def forum(slug: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = db.query(Subject).filter_by(slug=slug).first()
    if not s:
        raise HTTPException(404, "Subject not found")
    posts = db.query(ForumPost, User).join(User, User.id == ForumPost.user_id) \
        .filter(ForumPost.subject_id == s.id).order_by(ForumPost.id.desc()).limit(100).all()
    return [{"id": p.id, "title": p.title, "body": p.body, "author": u.name, "parent_post_id": p.parent_post_id,
             "created_at": p.created_at.isoformat()} for p, u in posts]


@router.post("/forum/{slug}")
def post_forum(slug: str, body: PostIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.query(Subject).filter_by(slug=slug).first()
    if not s:
        raise HTTPException(404, "Subject not found")
    if user.role == "parent":
        raise HTTPException(403, "Parents cannot post in student forums")
    p = ForumPost(subject_id=s.id, user_id=user.id, title=body.title, body=body.body,
                  parent_post_id=body.parent_post_id)
    db.add(p)
    db.commit()
    return {"id": p.id}


# ---------------- AI tutor ----------------
class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: int | None = None
    subject_slug: str | None = None


@router.post("/tutor/chat")
def chat(body: ChatIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role == "parent":
        raise HTTPException(403, "The tutor is for students and teachers")
    session = db.get(ChatSession, body.session_id) if body.session_id else None
    if body.session_id and (not session or session.user_id != user.id):
        raise HTTPException(404, "Session not found")
    if not session:
        subject = db.query(Subject).filter_by(slug=body.subject_slug).first() if body.subject_slug else None
        session = ChatSession(user_id=user.id, subject_id=subject.id if subject else None)
        db.add(session)
        db.flush()
    out = tutor.answer(db, body.message, body.subject_slug, user.grade, user.language)
    db.add(ChatMessage(session_id=session.id, role="user", content=body.message))
    db.add(ChatMessage(session_id=session.id, role="assistant", content=out.answer, agent_type=out.agent,
                       tokens_used=len(out.answer.split())))
    gm.touch_streak(db, user.id)
    db.commit()
    return {"session_id": session.id, **out.model_dump()}
