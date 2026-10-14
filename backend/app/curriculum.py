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
    apply_translations(db)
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


# ---------------------------------------------------------------------------------------------------
# Sinhala and Tamil translations: app/data/curriculum_i18n/<stem>.<lang>[.<part>].json
#   {"lessons": {"<English lesson title>": {"title": "...", "body": "..."}}, "names": {"<English module/topic>": "..."}}
# <stem> is the English file name without .json (e.g. accounting-12); a translation may be split into parts.
# ---------------------------------------------------------------------------------------------------
I18N = Path(__file__).parent / "data" / "curriculum_i18n"
LANGS = ("si", "ta")


def load_translations() -> dict[tuple[str, str], dict]:
    """(stem, lang) -> {"lessons": {...}, "names": {...}}, merged over all part files."""
    out: dict[tuple[str, str], dict] = {}
    for f in sorted(I18N.glob("*.json")):
        stem, lang, *_ = f.name[:-5].split(".")
        if lang not in LANGS:
            continue
        spec = json.loads(f.read_text(encoding="utf-8"))
        slot = out.setdefault((stem, lang), {"lessons": {}, "names": {}})
        slot["lessons"].update(spec.get("lessons", {}))
        slot["names"].update(spec.get("names", {}))
    return out


_names_cache: dict[str, dict[str, str]] | None = None


def name_for(lang: str, english: str) -> str:
    """Module/topic name in the learner's language (falls back to English)."""
    global _names_cache
    if _names_cache is None:
        _names_cache = {l: {} for l in LANGS}
        for (_, lang_), spec in load_translations().items():
            _names_cache[lang_].update(spec["names"])
    return _names_cache.get(lang, {}).get(english, english)


def apply_translations(db: Session) -> int:
    """Stores each translated lesson body and title next to the English one. Idempotent. Returns lessons updated."""
    changed = 0
    tr = load_translations()
    for f in files():
        spec = json.loads(f.read_text(encoding="utf-8"))
        subject = db.query(Subject).filter_by(slug=spec["subject"]).first()
        if not subject:
            continue
        for lang in LANGS:
            slot = tr.get((f.stem, lang))
            if not slot:
                continue
            for title, t in slot["lessons"].items():
                lesson = db.query(Lesson).join(Topic, Topic.id == Lesson.topic_id).join(Module, Module.id == Topic.module_id) \
                    .filter(Module.subject_id == subject.id, Lesson.name == title).first()
                if not lesson:
                    continue
                if lesson.content_json.get(lang) != t["body"] or lesson.content_json.get(f"name_{lang}") != t["title"]:
                    lesson.content_json = {**lesson.content_json, lang: t["body"], f"name_{lang}": t["title"]}
                    changed += 1
    stems = {f.stem for f in files()}
    for (stem, lang), slot in tr.items():  # translations of lessons that are not in a curriculum file (e.g. the seed lessons)
        if stem in stems:
            continue
        for title, t in slot["lessons"].items():
            for lesson in db.query(Lesson).filter(Lesson.name == title):
                if lesson.content_json.get(lang) != t["body"] or lesson.content_json.get(f"name_{lang}") != t["title"]:
                    lesson.content_json = {**lesson.content_json, lang: t["body"], f"name_{lang}": t["title"]}
                    changed += 1
    db.commit()
    return changed
