"""Adaptive-learning primitives: Bayesian Knowledge Tracing, SM-2 spaced repetition,
mastery gating and candidate-question scoring (weights from the blueprint)."""
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..models import Concept, ConceptMastery, ReviewCard

# BKT parameters
P_LEARN, P_SLIP, P_GUESS = 0.15, 0.1, 0.2
GATE_CONSECUTIVE = 3  # accounting: 3 consecutive correct answers to pass a gate


def bkt_update(p_known: float, correct: bool) -> float:
    if correct:
        posterior = p_known * (1 - P_SLIP) / (p_known * (1 - P_SLIP) + (1 - p_known) * P_GUESS)
    else:
        posterior = p_known * P_SLIP / (p_known * P_SLIP + (1 - p_known) * (1 - P_GUESS))
    return posterior + (1 - posterior) * P_LEARN


def next_action(mastery: float) -> str:
    if mastery < 0.4:
        return "review_prerequisites"
    if mastery <= 0.7:
        return "practice_current"
    return "advance"


def record_attempt(db: Session, user_id: int, concept_id: int, correct: bool) -> ConceptMastery:
    cm = db.query(ConceptMastery).filter_by(user_id=user_id, concept_id=concept_id).first()
    if not cm:
        cm = ConceptMastery(user_id=user_id, concept_id=concept_id, mastery_level=0.3,
                            attempts=0, consecutive_correct=0)
        db.add(cm)
        db.flush()  # a quiz can hold several questions on one concept; make the new row visible to the next lookup
    cm.mastery_level = bkt_update(cm.mastery_level, correct)
    cm.attempts += 1
    cm.consecutive_correct = cm.consecutive_correct + 1 if correct else 0
    cm.last_assessed_at = datetime.now(timezone.utc)
    return cm


def gate_passed(cm: ConceptMastery | None) -> bool:
    return bool(cm and cm.consecutive_correct >= GATE_CONSECUTIVE)


_PREREQ_CTE = text("""
WITH RECURSIVE chain(concept_id, depth) AS (
    SELECT prerequisite_concept_id, 1 FROM concept_prerequisites WHERE concept_id = :cid
    UNION
    SELECT cp.prerequisite_concept_id, chain.depth + 1
    FROM concept_prerequisites cp JOIN chain ON cp.concept_id = chain.concept_id
    WHERE chain.depth < 20
)
SELECT concept_id, MIN(depth) FROM chain GROUP BY concept_id ORDER BY MIN(depth)
""")


def prerequisite_chain(db: Session, concept_id: int) -> list[int]:
    """All transitive prerequisites (nearest first) via recursive CTE; works on SQLite and PostgreSQL."""
    return [r[0] for r in db.execute(_PREREQ_CTE, {"cid": concept_id}).all()]


def unmet_prerequisites(db: Session, user_id: int, concept_id: int) -> list[Concept]:
    unmet = []
    for pid in prerequisite_chain(db, concept_id):
        c = db.get(Concept, pid)
        cm = db.query(ConceptMastery).filter_by(user_id=user_id, concept_id=pid).first()
        if not cm or cm.mastery_level < c.mastery_threshold:
            unmet.append(c)
    return unmet


def score_candidate(difficulty_gap: float, path_distance: int, coherence: float, rng: random.Random | None = None) -> float:
    """Blueprint weights: difficulty alignment 0.4, knowledge relevance (shortest path) 0.3,
    learning-path coherence 0.2, stochastic diversity 0.1. Inputs normalised to [0,1] except distance."""
    rng = rng or random
    alignment = max(0.0, 1 - abs(difficulty_gap))
    relevance = 1 / (1 + path_distance)
    return 0.4 * alignment + 0.3 * relevance + 0.2 * coherence + 0.1 * rng.random()


# ---------------- SM-2 ----------------
def sm2(card: ReviewCard, quality: int, now: datetime | None = None) -> ReviewCard:
    """quality: 0-5 (<3 = lapse). Mutates and returns the card."""
    now = now or datetime.now(timezone.utc)
    if quality < 3:
        card.repetitions = 0
        card.interval_days = 1
    else:
        if card.repetitions == 0:
            card.interval_days = 1
        elif card.repetitions == 1:
            card.interval_days = 6
        else:
            card.interval_days = max(1, round(card.interval_days * card.ease_factor))
        card.repetitions += 1
    card.ease_factor = max(1.3, card.ease_factor + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    card.last_reviewed = now
    card.next_review_at = now + timedelta(days=card.interval_days)
    return card
