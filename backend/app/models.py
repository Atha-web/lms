"""Relational schema following the blueprint: curriculum, knowledge graph, event-sourced
progress, assessments, gamification, spaced repetition, AI chat, plus supporting tables
(schools for multi-tenancy, subscriptions, forum, notifications, RAG chunks)."""
import enum
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, enum.Enum):
    student = "student"
    teacher = "teacher"
    parent = "parent"
    admin = "admin"
    school_admin = "school_admin"


class School(Base):
    __tablename__ = "schools"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(200), unique=True, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), unique=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(200), nullable=True)
    role: Mapped[str] = mapped_column(String(20), default=Role.student.value)
    language: Mapped[str] = mapped_column(String(5), default="en")  # en | si | ta
    school_id: Mapped[int | None] = mapped_column(ForeignKey("schools.id"), nullable=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    grade: Mapped[str | None] = mapped_column(String(10), nullable=True)  # OL | 12 | 13
    private_mode: Mapped[bool] = mapped_column(Boolean, default=False)  # opt out of leaderboards
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OtpCode(Base):
    __tablename__ = "otp_codes"
    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(30), index=True)
    code_hash: Mapped[str] = mapped_column(String(200))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used: Mapped[bool] = mapped_column(Boolean, default=False)


# ---------------- curriculum ----------------
class Subject(Base):
    __tablename__ = "subjects"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(50), unique=True)
    modules: Mapped[list["Module"]] = relationship(back_populates="subject", order_by="Module.order")


class Module(Base):
    """A syllabus competency."""
    __tablename__ = "modules"
    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    name: Mapped[str] = mapped_column(String(200))
    order: Mapped[int] = mapped_column(Integer, default=0)
    grade: Mapped[str] = mapped_column(String(10), default="12")
    syllabus_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    prerequisite_module_id: Mapped[int | None] = mapped_column(ForeignKey("modules.id"), nullable=True)
    subject: Mapped[Subject] = relationship(back_populates="modules")
    topics: Mapped[list["Topic"]] = relationship(back_populates="module", order_by="Topic.order")


class Topic(Base):
    __tablename__ = "topics"
    id: Mapped[int] = mapped_column(primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("modules.id"))
    name: Mapped[str] = mapped_column(String(200))
    order: Mapped[int] = mapped_column(Integer, default=0)
    difficulty_level: Mapped[int] = mapped_column(Integer, default=1)
    module: Mapped[Module] = relationship(back_populates="topics")
    lessons: Mapped[list["Lesson"]] = relationship(back_populates="topic", order_by="Lesson.order")
    concepts: Mapped[list["Concept"]] = relationship(back_populates="topic")


class Lesson(Base):
    __tablename__ = "lessons"
    id: Mapped[int] = mapped_column(primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id"))
    name: Mapped[str] = mapped_column(String(200))
    content_type: Mapped[str] = mapped_column(String(20), default="text")  # text | video | workbook
    content_json: Mapped[dict] = mapped_column(JSON, default=dict)  # {"en": "...", "si": "...", "ta": "..."}
    order: Mapped[int] = mapped_column(Integer, default=0)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=15)
    topic: Mapped[Topic] = relationship(back_populates="lessons")


# ---------------- knowledge graph ----------------
class Concept(Base):
    __tablename__ = "concepts"
    id: Mapped[int] = mapped_column(primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    mastery_threshold: Mapped[float] = mapped_column(Float, default=0.7)
    topic: Mapped[Topic] = relationship(back_populates="concepts")


class ConceptPrerequisite(Base):
    __tablename__ = "concept_prerequisites"
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id"), primary_key=True)
    prerequisite_concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id"), primary_key=True)


class LearningOutcome(Base):
    __tablename__ = "learning_outcomes"
    id: Mapped[int] = mapped_column(primary_key=True)
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id"))
    description: Mapped[str] = mapped_column(Text)
    syllabus_reference: Mapped[str | None] = mapped_column(String(30), nullable=True)


# ---------------- progress (event sourced) ----------------
class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("user_id", "subject_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[str] = mapped_column(String(20), default="active")


class ProgressEvent(Base):
    """Immutable append-only log. Never update or delete rows."""
    __tablename__ = "progress_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id"), nullable=True)
    concept_id: Mapped[int | None] = mapped_column(ForeignKey("concepts.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(40))  # lesson_completed | quiz_attempt | hint_used | ...
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    time_spent_seconds: Mapped[int] = mapped_column(Integer, default=0)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class ConceptMastery(Base):
    __tablename__ = "concept_mastery"
    __table_args__ = (UniqueConstraint("user_id", "concept_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id"))
    mastery_level: Mapped[float] = mapped_column(Float, default=0.3)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    consecutive_correct: Mapped[int] = mapped_column(Integer, default=0)
    last_assessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------- assessments ----------------
class Question(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    concept_id: Mapped[int | None] = mapped_column(ForeignKey("concepts.id"), nullable=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    question_type: Mapped[str] = mapped_column(String(20))  # mcq | true_false | fill_blank | numeric | structured
    # mcq: {"text","options":[..],"answer":idx,"explanation"}; numeric: {"text","answer":float,"tolerance"}
    content_json: Mapped[dict] = mapped_column(JSON)
    difficulty: Mapped[int] = mapped_column(Integer, default=2)
    source: Mapped[str] = mapped_column(String(30), default="seed")  # seed | past_paper | generated
    paper_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    marks: Mapped[int] = mapped_column(Integer, default=2)
    topic: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)  # past-paper topic label
    paper: Mapped[str | None] = mapped_column(String(3), nullable=True)  # I | II


class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    assessment_type: Mapped[str] = mapped_column(String(20))  # past_paper | mock | quiz
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    time_limit_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    question_ids: Mapped[list] = mapped_column(JSON, default=list)


class Attempt(Base):
    __tablename__ = "attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[float] = mapped_column(Float, default=0)
    max_score: Mapped[float] = mapped_column(Float, default=0)
    answers: Mapped[list["Answer"]] = relationship(back_populates="attempt")


class Answer(Base):
    __tablename__ = "answers"
    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("attempts.id"))
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    answer_json: Mapped[dict] = mapped_column(JSON)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    marks_awarded: Mapped[float] = mapped_column(Float, default=0)
    feedback: Mapped[str] = mapped_column(Text, default="")
    attempt: Mapped[Attempt] = relationship(back_populates="answers")


# ---------------- gamification ----------------
class Badge(Base):
    __tablename__ = "badges"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(300))
    icon: Mapped[str] = mapped_column(String(20), default="🏅")
    criteria_json: Mapped[dict] = mapped_column(JSON, default=dict)


class UserBadge(Base):
    __tablename__ = "user_badges"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    badge_id: Mapped[int] = mapped_column(ForeignKey("badges.id"), primary_key=True)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class XpEvent(Base):
    __tablename__ = "xp_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    xp_amount: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Streak(Base):
    __tablename__ = "streaks"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    current_streak: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0)
    last_activity_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    freezes_available: Mapped[int] = mapped_column(Integer, default=1)  # one weekly freeze
    freeze_reset_on: Mapped[date | None] = mapped_column(Date, nullable=True)


# ---------------- spaced repetition ----------------
class ReviewCard(Base):
    __tablename__ = "review_cards"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    concept_id: Mapped[int | None] = mapped_column(ForeignKey("concepts.id"), nullable=True)
    front_content: Mapped[str] = mapped_column(Text)
    back_content: Mapped[str] = mapped_column(Text)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_review_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ---------------- AI ----------------
class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("subjects.id"), nullable=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    messages: Mapped[list["ChatMessage"]] = relationship(back_populates="session", order_by="ChatMessage.id")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("chat_sessions.id"))
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    agent_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    session: Mapped[ChatSession] = relationship(back_populates="messages")


class ContentChunk(Base):
    """RAG store. `embedding` is a JSON vector; on PostgreSQL migrate to a pgvector column."""
    __tablename__ = "content_chunks"
    id: Mapped[int] = mapped_column(primary_key=True)
    subject_slug: Mapped[str] = mapped_column(String(50), index=True)
    grade: Mapped[str] = mapped_column(String(10))
    chapter_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    topic: Mapped[str] = mapped_column(String(200))
    content_type: Mapped[str] = mapped_column(String(20), default="theory")
    source: Mapped[str] = mapped_column(String(30), default="textbook")
    syllabus_reference: Mapped[str | None] = mapped_column(String(30), nullable=True)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list] = mapped_column(JSON, default=list)


# ---------------- community and notifications ----------------
class ForumPost(Base):
    __tablename__ = "forum_posts"
    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    parent_post_id: Mapped[int | None] = mapped_column(ForeignKey("forum_posts.id"), nullable=True)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    channel: Mapped[str] = mapped_column(String(10), default="push")  # push | sms
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    sent: Mapped[bool] = mapped_column(Boolean, default=False)  # outbox; a worker delivers via gateway
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PastPaperLink(Base):
    """Catalog of official past papers, teacher guides and textbooks (govdoc.lk pages). PDFs are stored on disk, not in
    the database or git; copyright belongs to the Department of Examinations / NIE / EPD (see CLAUDE.md)."""
    __tablename__ = "past_paper_links"
    __table_args__ = (UniqueConstraint("url"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    subject_slug: Mapped[str] = mapped_column(String(50), index=True)  # accounting | economics | business-studies | ol-business-accounting
    level: Mapped[str] = mapped_column(String(2))  # AL | OL
    year: Mapped[int] = mapped_column(Integer, index=True)
    kind: Mapped[str] = mapped_column(String(20))  # paper (specific listing) | year_archive (category page)
    title: Mapped[str] = mapped_column(String(300))
    url: Mapped[str] = mapped_column(String(500))
    media: Mapped[str] = mapped_column(String(20), default="")  # comma list of si,ta,en offered on the page
    source: Mapped[str] = mapped_column(String(50), default="govdoc.lk")


class TopicForecast(Base):
    """Per-topic forecast for the next A/L exam, derived from the past-paper topic analysis."""
    __tablename__ = "topic_forecasts"
    __table_args__ = (UniqueConstraint("subject_slug", "topic"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    subject_slug: Mapped[str] = mapped_column(String(50), index=True)
    topic: Mapped[str] = mapped_column(String(120))
    paper2_likelihood: Mapped[float] = mapped_column(Float)
    paper1_expected: Mapped[float] = mapped_column(Float)
    trend: Mapped[str] = mapped_column(String(10))  # rising | steady | falling
    band: Mapped[str] = mapped_column(String(15))
    last_in_paper2: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Note(Base):
    """A learner's private notepad entry (never shared; deleted with the user)."""
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    subject_slug: Mapped[str | None] = mapped_column(String(40), nullable=True)
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
