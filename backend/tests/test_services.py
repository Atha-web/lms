from datetime import date, datetime, timedelta, timezone

from app.models import ReviewCard
from app.services import accounting as acc
from app.services import gamification as gm
from app.services import learning, tutor


def test_journal_validation_balanced_and_unbalanced():
    ok = acc.validate_journal_entry([{"account": "Purchases", "debit": 5000}, {"account": "Cash", "credit": 5000}])
    assert ok["valid"]
    bad = acc.validate_journal_entry([{"account": "Purchases", "debit": 5000}, {"account": "Cash", "credit": 4500}])
    assert not bad["valid"] and "500.00" in bad["errors"][0]


def test_ledger_trial_balance_and_statements():
    entries = [
        {"lines": [{"account": "Cash", "debit": 100000}, {"account": "Capital", "credit": 100000}]},
        {"lines": [{"account": "Purchases", "debit": 30000}, {"account": "Cash", "credit": 30000}]},
    ]
    ledger = acc.post_to_ledger(entries)
    assert ledger["Cash"]["balance"] == "70000.00" and ledger["Cash"]["side"] == "Dr"
    tb = acc.trial_balance(ledger)
    assert tb["balanced"] and tb["total_debit"] == "100000.00"
    inc = acc.income_statement({"Sales": ("income", 80000), "Purchases": ("cogs", 30000), "Rent": ("expense", 10000)})
    assert inc["gross_profit"] == "50000.00" and inc["net_profit"] == "40000.00"
    bs = acc.balance_sheet({"Cash": 150000}, {"Loan": 20000}, capital=100000, net_profit=40000, drawings=10000)
    assert bs["balanced"]


def test_ledger_rejects_invalid_entry():
    try:
        acc.post_to_ledger([{"lines": [{"account": "Cash", "debit": 10}, {"account": "X", "credit": 5}]}])
        assert False
    except ValueError:
        pass


def test_decimal_precision():
    assert acc.check_answer("0.30", 0.1 + 0.2)


def test_bkt_and_thresholds():
    p = 0.3
    for _ in range(4):
        p = learning.bkt_update(p, True)
    assert p > 0.7 and learning.next_action(p) == "advance"
    assert learning.next_action(0.2) == "review_prerequisites"
    assert learning.next_action(0.5) == "practice_current"
    assert learning.bkt_update(0.5, False) < 0.5 + 0.15


def test_sm2_schedule():
    card = ReviewCard(user_id=1, front_content="f", back_content="b", ease_factor=2.5, interval_days=0, repetitions=0)
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    learning.sm2(card, 5, now)
    assert card.interval_days == 1
    learning.sm2(card, 5, now)
    assert card.interval_days == 6
    learning.sm2(card, 5, now)
    assert card.interval_days == round(6 * card.ease_factor) or card.interval_days > 6
    learning.sm2(card, 1, now)
    assert card.interval_days == 1 and card.repetitions == 0
    assert card.ease_factor >= 1.3


def test_prerequisite_chain_recursive_cte(db_session):
    from app.models import Concept
    with db_session() as db:
        fs = db.query(Concept).filter_by(name="Financial statements").one()
        names = [db.get(Concept, i).name for i in learning.prerequisite_chain(db, fs.id)]
        assert names[0] == "Adjusting entries"
        assert names[-1] == "Accounting equation" and "Trial balance" in names


def test_xp_levels_and_streak(db_session):
    assert gm.quiz_xp(10) == 0 and gm.quiz_xp(100) == 50 and gm.quiz_xp(20) == 20
    assert gm.level_for(0)["title"] == "Apprentice Bookkeeper"
    assert gm.level_for(2500)["title"] == "Chief Financial Officer"
    with db_session() as db:
        from app.models import User
        u = User(name="a", email="a@a.com", role="student")
        db.add(u)
        db.flush()
        d = date(2026, 3, 2)
        gm.touch_streak(db, u.id, d)
        assert gm.touch_streak(db, u.id, d + timedelta(days=1)).current_streak == 2
        assert gm.touch_streak(db, u.id, d + timedelta(days=3)).current_streak == 3  # freeze used
        assert gm.touch_streak(db, u.id, d + timedelta(days=6)).current_streak == 1  # no freeze left


def test_router_and_low_confidence(db_session):
    assert tutor.route("Explain how depreciation affects the balance sheet")[0] == "accounting"
    assert tutor.route("Explain elasticity of demand")[0] == "economics"
    with db_session() as db:
        out = tutor.answer(db, "How does depreciation affect the balance sheet?", None, "12", "en")
        assert out.agent == "accounting" and "Depreciation" in out.answer or "depreciation" in out.answer
        weak = tutor.answer(db, "zzzz qqqq", "accounting", "12", "en")
        assert weak.confidence < 0.2 and "not confident" in weak.answer


def test_tutor_visuals():
    from app.services import visuals
    assert visuals.pick("Explain price elasticity of demand")["kind"] == "chart"
    assert len(visuals.pick("What causes an increase in demand?")["lines"]) == 3
    swot = visuals.pick("What is a SWOT analysis?")
    assert swot["kind"] == "boxes" and len(swot["boxes"]) == 4
    ta = visuals.pick("Record a credit sale of Rs 25,000")
    assert ta["kind"] == "taccounts" and ta["accounts"][0]["debit"][0]["amount"] == "25,000.00"
    assert "illustrative" not in ta["caption"]
    assert "illustrative" in visuals.pick("How do I record a credit sale?")["caption"]
    assert visuals.pick("Hello there") is None


def test_review_explains_wrong_answers_with_a_different_example():
    import random
    from app.services import review
    c = {"text": "A machine costs Rs. 120,000, residual value Rs. 20,000, life 5 years. Annual straight-line depreciation?",
         "answer": 20000, "explanation": "(120,000 - 20,000) / 5 = 20,000."}
    for seed in range(40):
        r = review.build("numeric", c, "100000", "Accounting", "Adjusting entries", random.Random(seed))
        assert r["correct_answer"] == "20,000" and r["your_answer"] == "100000" and r["how"]
        assert r["example"]["title"] and r["example"]["steps"] and r["example"]["answer"]
        assert not set(review._numbers(r["example"]["problem"])) & {120000.0, 20000.0}
    assert "wrong way round" in review.build("numeric", {"text": "ratio", "answer": 2, "explanation": "x"}, "0.5", None, None)["why"]
    mcq = {"text": "q", "options": ["a", "b", "c"], "answer": 1, "explanation": "Because b."}
    r = review.build("mcq", mcq, 0, None, "Journal entry")
    assert "You chose" in r["why"] and r["correct_answer"] == "b" and r["example"]
    assert review.build("mcq", mcq, None, None, None)["your_answer"] is None
    assert review.build("structured", {"text": "t"}, "x", None, None) is None
