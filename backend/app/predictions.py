"""Loads the topic forecasts and the original 'predicted practice' questions from app/data/.

The forecasts come from the past-paper topic analysis (see the `method` text in data/predictions.json). The
questions are newly written practice items for the forecast topics; none of them are real exam questions."""
import json
from pathlib import Path

from sqlalchemy.orm import Session

from .models import Question, Subject, TopicForecast

DATA = Path(__file__).parent / "data"
PREDICTED_SOURCE = "predicted"
PAPER_SOURCE = "model_paper"
OL_SOURCE = "ol_practice"


def load_meta() -> dict:
    return json.loads((DATA / "predictions.json").read_text(encoding="utf-8"))


def seed_predictions(db: Session) -> None:
    meta = load_meta()
    if not db.query(TopicForecast).first():
        for slug, info in meta["subjects"].items():
            for t in info["topics"]:
                db.add(TopicForecast(subject_slug=slug, topic=t["topic"], paper2_likelihood=t["paper2_likelihood"],
                                     paper1_expected=t["paper1_expected_questions"], trend=t["trend"],
                                     band=t["band"], last_in_paper2=t["last_in_paper2"]))
    qfile = DATA / "predicted_questions.json"
    if qfile.exists() and not db.query(Question).filter_by(source=PREDICTED_SOURCE).first():
        subjects = {s.slug: s.id for s in db.query(Subject)}
        for slug, items in json.loads(qfile.read_text(encoding="utf-8")).items():
            for q in items:
                db.add(Question(subject_id=subjects[slug], question_type=q["type"], content_json=q["content"],
                                difficulty=q["difficulty"], marks=q["marks"], source=PREDICTED_SOURCE,
                                topic=q["topic"], paper=q["paper"]))
    seed_ol_questions(db)
    seed_paper_mcqs(db)
    db.commit()


def seed_paper_mcqs(db: Session) -> None:
    """Adds the multiple-choice items of the original model papers to the question bank, so quizzes and mock exams
    draw on hundreds of items instead of repeating a handful. Idempotent; duplicates (same text) are skipped."""
    from .exampapers import load_all
    subjects = {s.slug: s.id for s in db.query(Subject)}
    by_id = {v: k for k, v in subjects.items()}
    # already stored items are skipped, so adding a paper later only adds that paper's questions
    seen: set[tuple[str, str]] = {(by_id.get(q.subject_id, ""), q.content_json.get("text", ""))
                                  for q in db.query(Question).filter_by(source=PAPER_SOURCE)}
    for p in load_all().values():
        sid = subjects.get(p["subject"])
        if sid is None:
            continue
        for q in p["paper1"]["questions"]:
            if q["type"] != "mcq" or (p["subject"], q["text"]) in seen:
                continue
            seen.add((p["subject"], q["text"]))
            db.add(Question(subject_id=sid, question_type="mcq", marks=q["marks"], source=PAPER_SOURCE, topic=q["topic"],
                            paper="I", content_json={"text": q["text"], "options": q["options"], "answer": q["answer_index"],
                                                     "explanation": q.get("explanation", "")}))


def seed_ol_questions(db: Session) -> None:
    """The original O/L Business & Accounting practice questions (data/ol_questions.json). Idempotent."""
    qfile = DATA / "ol_questions.json"
    if not qfile.exists() or db.query(Question).filter_by(source=OL_SOURCE).first():
        return
    subjects = {s.slug: s.id for s in db.query(Subject)}
    for slug, items in json.loads(qfile.read_text(encoding="utf-8")).items():
        if slug not in subjects:
            continue
        for q in items:
            db.add(Question(subject_id=subjects[slug], question_type=q["type"], content_json=q["content"],
                            difficulty=q.get("difficulty", 2), marks=q.get("marks", 1), source=OL_SOURCE,
                            topic=q["topic"], paper=q.get("paper", "I")))
