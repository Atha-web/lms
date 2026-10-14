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
    seed_paper_mcqs(db)
    db.commit()


def seed_paper_mcqs(db: Session) -> None:
    """Adds the multiple-choice items of the original model papers to the question bank, so quizzes and mock exams
    draw on hundreds of items instead of repeating a handful. Idempotent; duplicates (same text) are skipped."""
    from .exampapers import load_all
    if db.query(Question).filter_by(source=PAPER_SOURCE).first():
        return
    subjects = {s.slug: s.id for s in db.query(Subject)}
    seen: set[tuple[str, str]] = set()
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
