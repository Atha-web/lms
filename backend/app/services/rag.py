"""Retrieval: metadata filter (subject, grade, chapter) first, then semantic ranking within that subset.

The default embedder is a deterministic hashed bag-of-words vector so the system runs offline and in
tests. Swap `embed` for a multilingual model (Cohere embed-multilingual-v3 / text-embedding-3-small) and
move `ContentChunk.embedding` to a pgvector column in production; the interface stays the same.
"""
import hashlib
import math
import re

from sqlalchemy.orm import Session

from ..models import ContentChunk

DIM = 2048
LOW_CONFIDENCE = 0.12
_STOP = {"the", "a", "an", "of", "and", "or", "to", "in", "is", "are", "how", "what", "does", "do", "it",
         "on", "for", "with", "as", "by", "explain", "me", "my", "i", "this", "that", "be", "can"}


def tokenize(s: str) -> list[str]:
    # \w keeps Sinhala/Tamil letters; short tokens and stopwords are dropped
    return [t for t in re.findall(r"\w+", s.lower()) if len(t) > 1 and t not in _STOP]


def embed(s: str) -> list[float]:
    v = [0.0] * DIM
    for t in tokenize(s):
        h = int(hashlib.md5(t.encode()).hexdigest(), 16)
        v[h % DIM] += 1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b)) if a and b else 0.0


def index_chunk(db: Session, **fields) -> ContentChunk:
    chunk = ContentChunk(embedding=embed(fields["topic"] + " " + fields["text"]), **fields)
    db.add(chunk)
    return chunk


def retrieve(db: Session, query: str, subject_slug: str | None = None, grade: str | None = None,
             chapter: int | None = None, k: int = 3) -> list[dict]:
    q = db.query(ContentChunk)
    if subject_slug:
        q = q.filter(ContentChunk.subject_slug == subject_slug)
    if grade:
        q = q.filter(ContentChunk.grade == grade)
    if chapter is not None:
        q = q.filter(ContentChunk.chapter_number == chapter)
    qv = embed(query)
    qtokens = set(tokenize(query))
    # require real lexical overlap so hash collisions cannot produce false confidence
    scored = sorted(((cosine(qv, c.embedding), c) for c in q.all()
                     if qtokens & set(tokenize(c.topic + " " + c.text))), key=lambda t: -t[0])
    return [{"score": round(s, 3), "topic": c.topic, "text": c.text, "source": c.source,
             "syllabus_reference": c.syllabus_reference, "chapter": c.chapter_number}
            for s, c in scored[:k] if s > 0]


def is_confident(hits: list[dict]) -> bool:
    return bool(hits) and hits[0]["score"] >= LOW_CONFIDENCE
