"""XP tied to evidence of learning (not time-in-app), commerce-themed levels, streaks with a weekly freeze."""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import Badge, ProgressEvent, Streak, User, UserBadge, XpEvent

LEVELS = [(0, "Apprentice Bookkeeper"), (200, "Junior Accountant"),
          (800, "Financial Analyst"), (2000, "Chief Financial Officer")]

BADGES = [
    ("first_lesson", "First Entry", "Completed your first lesson", "📘"),
    ("streak_7", "Week Streak", "7-day study streak", "🔥"),
    ("quiz_ace", "Quiz Ace", "Scored 90%+ on a quiz", "🎯"),
    ("balanced_books", "Balanced Books", "Balanced a trial balance in the workbook", "⚖️"),
    ("paper_finisher", "Paper Finisher", "Completed a full past paper", "📝"),
]


def level_for(xp: int) -> dict:
    idx = max(i for i, (threshold, _) in enumerate(LEVELS) if xp >= threshold)
    nxt = LEVELS[idx + 1][0] if idx + 1 < len(LEVELS) else None
    return {"level": idx + 1, "title": LEVELS[idx][1], "next_level_xp": nxt}


def quiz_xp(score_pct: float) -> int:
    """20-50 XP scaled by score; nothing for <20% so guessing is not rewarded."""
    if score_pct < 20:
        return 0
    return round(20 + 30 * (score_pct - 20) / 80)


def total_xp(db: Session, user_id: int) -> int:
    return db.query(func.coalesce(func.sum(XpEvent.xp_amount), 0)).filter_by(user_id=user_id).scalar()


def award_xp(db: Session, user_id: int, amount: int, reason: str) -> int:
    if amount > 0:
        db.add(XpEvent(user_id=user_id, xp_amount=amount, reason=reason))
    return amount


def award_badge(db: Session, user_id: int, code: str) -> Badge | None:
    badge = db.query(Badge).filter_by(code=code).first()
    if badge and not db.get(UserBadge, (user_id, badge.id)):
        db.add(UserBadge(user_id=user_id, badge_id=badge.id))
        return badge
    return None


def touch_streak(db: Session, user_id: int, today: date | None = None) -> Streak:
    """Daily activity updates the streak. One freeze per week forgives a single missed day."""
    today = today or datetime.now(timezone.utc).date()
    s = db.get(Streak, user_id)
    if not s:
        s = Streak(user_id=user_id, current_streak=0, longest_streak=0, freezes_available=1)
        db.add(s)
        db.flush()
    if not s.freeze_reset_on or today >= s.freeze_reset_on:
        s.freezes_available = 1
        s.freeze_reset_on = today + timedelta(days=7)
    if s.last_activity_date == today:
        return s
    gap = (today - s.last_activity_date).days if s.last_activity_date else None
    if gap is None or gap > 2:
        s.current_streak = 1
    elif gap == 1:
        s.current_streak += 1
    elif gap == 2 and s.freezes_available > 0:
        s.freezes_available -= 1
        s.current_streak += 1
    else:
        s.current_streak = 1
    s.longest_streak = max(s.longest_streak, s.current_streak)
    s.last_activity_date = today
    if s.current_streak >= 7:
        award_badge(db, user_id, "streak_7")
    return s


def leaderboard(db: Session, user: User, limit: int = 10) -> list[dict]:
    """Peer-group scoped (same school; or same grade if no school); private-mode users are excluded."""
    q = db.query(User).filter(User.role == "student", User.private_mode.is_(False))
    q = q.filter(User.school_id == user.school_id) if user.school_id else q.filter(User.grade == user.grade)
    rows = []
    for u in q.all():
        rows.append({"user_id": u.id, "name": u.name, "xp": total_xp(db, u.id)})
    rows.sort(key=lambda r: -r["xp"])
    return rows[:limit]


def lessons_completed(db: Session, user_id: int) -> int:
    return db.query(ProgressEvent).filter_by(user_id=user_id, event_type="lesson_completed").count()
