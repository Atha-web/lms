"""The learner's private notepad: create, edit, search, pin and delete notes."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Note, User
from ..security import learner

router = APIRouter(prefix="/api/notes", tags=["notes"])
MAX_NOTES = 500  # per user, so the notepad cannot be used to fill the database


class NoteIn(BaseModel):
    title: str = Field(default="", max_length=200)
    body: str = Field(default="", max_length=20000)
    subject_slug: str | None = Field(default=None, max_length=40)
    pinned: bool = False


def out(n: Note) -> dict:
    return {"id": n.id, "title": n.title, "body": n.body, "subject_slug": n.subject_slug, "pinned": n.pinned,
            "created_at": n.created_at, "updated_at": n.updated_at}


def mine(db: Session, user: User, note_id: int) -> Note:
    n = db.get(Note, note_id)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Note not found")
    return n


@router.get("")
def list_notes(q: str | None = None, subject: str | None = None, user: User = Depends(learner), db: Session = Depends(get_db)):
    query = db.query(Note).filter(Note.user_id == user.id)
    if subject:
        query = query.filter(Note.subject_slug == subject)
    if q:
        like = f"%{q.strip().replace('%', '').replace('_', '')}%"
        query = query.filter(Note.title.ilike(like) | Note.body.ilike(like))
    return [out(n) for n in query.order_by(Note.pinned.desc(), Note.updated_at.desc()).all()]


@router.post("")
def create_note(body: NoteIn, user: User = Depends(learner), db: Session = Depends(get_db)):
    if db.query(Note).filter(Note.user_id == user.id).count() >= MAX_NOTES:
        raise HTTPException(409, f"You can keep up to {MAX_NOTES} notes. Delete some to add more.")
    n = Note(user_id=user.id, **body.model_dump())
    db.add(n)
    db.commit()
    return out(n)


@router.put("/{note_id}")
def update_note(note_id: int, body: NoteIn, user: User = Depends(learner), db: Session = Depends(get_db)):
    n = mine(db, user, note_id)
    for k, v in body.model_dump().items():
        setattr(n, k, v)
    db.commit()
    return out(n)


@router.delete("/{note_id}")
def delete_note(note_id: int, user: User = Depends(learner), db: Session = Depends(get_db)):
    db.delete(mine(db, user, note_id))
    db.commit()
    return {"ok": True}
