"""Loads the original lesson content in app/data/curriculum/*.json into modules, topics and lessons.

Each file holds one subject and grade: {"subject", "grade", "modules": [{"name", "topics": [{"name", "lessons":
[{"title", "minutes", "body"}]}]}]}. Lesson bodies use a tiny markup (see frontend `LessonBody`): "## " headings,
"- " bullets, "> " worked-example lines, blank lines between paragraphs. Loading is idempotent: modules, topics and
lessons are matched by name, so adding a file or a lesson and re-running `python -m app.seed` only adds what is new."""
import json
from pathlib import Path

from sqlalchemy.orm import Session

from .models import ContentChunk, Lesson, Module, Subject, Topic
from .services import rag

DATA = Path(__file__).parent / "data" / "curriculum"
SUBJECT_NAMES = {"accounting": "Accounting", "economics": "Economics", "business-studies": "Business Studies",
                 "ol-business-accounting": "O/L Business & Accounting Studies"}


def files() -> list[Path]:
    return sorted(DATA.glob("*.json"))


def seed_curriculum(db: Session) -> int:
    """Adds any lessons from the data files that are not in the database yet. Returns how many were added."""
    added = 0
    for f in files():
        spec = json.loads(f.read_text(encoding="utf-8"))
        slug = spec["subject"]
        subject = db.query(Subject).filter_by(slug=slug).first()
        if not subject:
            subject = Subject(name=SUBJECT_NAMES.get(slug, slug), slug=slug)
            db.add(subject)
            db.flush()
        for mspec in spec["modules"]:
            module = db.query(Module).filter_by(subject_id=subject.id, name=mspec["name"], grade=spec["grade"]).first()
            if not module:
                order = (db.query(Module).filter_by(subject_id=subject.id).count()) + 1
                module = Module(subject_id=subject.id, name=mspec["name"], grade=spec["grade"], order=order)
                db.add(module)
                db.flush()
            for tspec in mspec["topics"]:
                topic = db.query(Topic).join(Module, Module.id == Topic.module_id) \
                    .filter(Module.subject_id == subject.id, Topic.name == tspec["name"]).first()
                if not topic:
                    topic = Topic(module_id=module.id, name=tspec["name"], order=db.query(Topic).filter_by(module_id=module.id).count() + 1)
                    db.add(topic)
                    db.flush()
                have = {l.name for l in db.query(Lesson).filter_by(topic_id=topic.id)}
                for lspec in tspec["lessons"]:
                    if lspec["title"] in have:
                        continue
                    db.add(Lesson(topic_id=topic.id, name=lspec["title"], content_json={"en": lspec["body"]},
                                  order=db.query(Lesson).filter_by(topic_id=topic.id).count() + 1,
                                  duration_minutes=lspec.get("minutes", 15)))
                    db.flush()
                    added += 1
    db.commit()
    index_lessons(db)
    return added


def index_lessons(db: Session) -> int:
    """Makes every lesson searchable by the tutor: one chunk per section, matched by lesson title (idempotent)."""
    have = {(c.subject_slug, c.topic) for c in db.query(ContentChunk.subject_slug, ContentChunk.topic)}
    added = 0
    rows = db.query(Lesson, Module, Subject).join(Topic, Topic.id == Lesson.topic_id) \
        .join(Module, Module.id == Topic.module_id).join(Subject, Subject.id == Module.subject_id).all()
    for lesson, module, subject in rows:
        title = f"{lesson.name}"
        if (subject.slug, title) in have or not lesson.content_json.get("en"):
            continue
        body = lesson.content_json["en"]
        sections = [x.strip() for x in ("\n" + body).split("\n## ") if x.strip()]
        for sec in sections:
            text = " ".join(line.lstrip("-> ").strip() for line in sec.splitlines() if line.strip())
            rag.index_chunk(db, subject_slug=subject.slug, grade=module.grade, topic=title, text=text[:1500])
            added += 1
    db.commit()
    return added
