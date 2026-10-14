"""Seed demo curriculum. Content here is ORIGINAL sample material, not government textbook or past-paper
text (licensing is unresolved, see CLAUDE.md). Module names follow the themes in the blueprint; the
`syllabus_code` values are left empty for curriculum experts to map to official NIE competency codes.
Run: python -m app.seed"""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .db import Base, SessionLocal, engine
from .models import (Assessment, Badge, Concept, ConceptMastery, ContentChunk, ConceptPrerequisite, Lesson, Module, ProgressEvent, Question, School,
                     Streak, Subject, Topic, User)
from .past_papers import seed_links
from .curriculum import seed_curriculum
from .predictions import seed_predictions
from .security import hash_secret
from .services import gamification, rag

# subject slug -> [(module, grade, [(topic, [(concept, description)])])]
CURRICULUM = {
    ("accounting", "Accounting"): [
        ("Accounting equation and double entry", "12", [
            ("Accounting equation", [("Accounting equation", "Assets = Liabilities + Capital; every transaction keeps it balanced.")]),
            ("Journal entries", [("Journal entry", "A record of a transaction as equal debits and credits.")]),
            ("Ledger and trial balance", [("Ledger posting", "Transferring journal entries to T-accounts with running balances."),
                                          ("Trial balance", "A list of ledger balances proving total debits equal total credits.")]),
        ]),
        ("Financial statements", "12", [
            ("Adjustments and statements", [("Adjusting entries", "Accruals, prepayments, depreciation and bad debts applied at period end."),
                                            ("Financial statements", "Income statement and statement of financial position.")]),
        ]),
        ("Ratio analysis", "13", [("Ratios", [("Ratio analysis", "Liquidity, profitability and efficiency ratios derived from the statements.")])]),
    ],
    ("economics", "Economics"): [
        ("Foundations of economics", "12", [
            ("Scarcity and choice", [("Scarcity and choice", "Unlimited wants, limited resources: choices carry opportunity cost.")]),
            ("Demand and supply", [("Demand and supply", "Price is set where quantity demanded equals quantity supplied."),
                                   ("Market equilibrium", "The price at which the market clears.")]),
            ("Elasticity", [("Elasticity", "Responsiveness of quantity to price: %change in quantity / %change in price.")]),
        ]),
        ("National income and money", "13", [("National income", [("National income", "GDP measures total output of an economy in a period.")])]),
    ],
    ("business-studies", "Business Studies"): [
        ("Business environment", "12", [
            ("Business analysis tools", [("SWOT analysis", "Internal strengths and weaknesses, external opportunities and threats."),
                                         ("PESTLE analysis", "Political, economic, social, technological, legal and environmental factors.")]),
        ]),
        ("Marketing", "13", [("Marketing mix", [("Marketing mix", "Product, price, place and promotion decisions that reach a target market.")])]),
    ],
}

# prerequisite chains (blueprint examples): concept name -> prerequisite concept name
PREREQS = {
    "Journal entry": "Accounting equation", "Ledger posting": "Journal entry", "Trial balance": "Ledger posting",
    "Adjusting entries": "Trial balance", "Financial statements": "Adjusting entries",
    "Ratio analysis": "Financial statements",
    "Demand and supply": "Scarcity and choice", "Market equilibrium": "Demand and supply",
    "Elasticity": "Market equilibrium", "National income": "Elasticity",
}

LESSONS = {
    "Accounting equation": {
        "en": "Every business transaction changes at least two items but the equation Assets = Liabilities + "
              "Capital always stays balanced. Example: the owner invests Rs. 100,000 cash. Assets (cash) rise by "
              "100,000 and Capital rises by 100,000.",
        "si": "සෑම ව්‍යාපාරික ගනුදෙනුවකදීම වත්කම් = වගකීම් + ප්‍රාග්ධනය යන සමීකරණය සමතුලිතව පවතී. (පරිවර්තනය විෂය විශේෂඥයෙකු විසින් සමාලෝචනය කළ යුතුය.)"},
    "Journal entries": {
        "en": "A journal entry records one transaction with equal debits and credits. Debit what comes in or "
              "what is spent, credit what goes out or what is owed. Example: bought goods for cash Rs. 5,000: "
              "Dr Purchases 5,000, Cr Cash 5,000."},
    "Demand and supply": {
        "en": "When price rises, quantity demanded falls and quantity supplied rises. The market clears where the "
              "two curves meet. A shift in demand moves the equilibrium price and quantity in the same direction."},
    "SWOT analysis": {
        "en": "SWOT sorts factors into internal (strengths, weaknesses) and external (opportunities, threats). "
              "Use it to link a firm's capabilities to its environment before choosing a strategy."},
}

CHUNKS = [
    ("accounting", "12", "Credit sales and receivables", "A credit sale is a sale where the customer pays later. How to record a credit sale: at the sale date debit Trade receivables (debtors) and credit Sales (revenue) for the invoice amount, including any VAT collected. When the customer pays, debit Cash or Bank and credit Trade receivables. Revenue is recognised when the goods are delivered, not when the cash arrives. Example: goods sold on credit for Rs. 50,000: Dr Trade receivables 50,000, Cr Sales 50,000. If the customer returns goods: Dr Sales returns, Cr Trade receivables."),
    ("accounting", "12", "Accounting equation", "The accounting equation states Assets = Liabilities + Capital. Every transaction affects at least two items and the equation always remains in balance. Example: the owner invests cash; assets and capital both increase."),
    ("accounting", "12", "Journal entries", "A journal entry records a transaction using double entry: total debits equal total credits. Debit the account that receives value, credit the account that gives value. Example: purchase of goods for cash: Dr Purchases, Cr Cash."),
    ("accounting", "12", "Depreciation", "Depreciation spreads the cost of a non-current asset over its useful life. Straight line: (cost - residual value) / useful life. The expense is debited to depreciation expense and credited to accumulated depreciation, which reduces the asset on the balance sheet and the profit in the income statement."),
    ("accounting", "12", "Trial balance", "A trial balance lists every ledger balance in debit and credit columns. If totals differ there is an error such as a one-sided posting or a transposed figure. A balanced trial balance does not prove there are no errors, for example omission or compensating errors."),
    ("accounting", "13", "Ratio analysis", "The current ratio is current assets divided by current liabilities, measuring liquidity. Gross profit margin is gross profit divided by revenue. Return on equity is net profit divided by equity."),
    ("economics", "12", "Demand and supply", "Demand shows quantity buyers want at each price; supply shows quantity sellers offer. Equilibrium price is where they are equal. An increase in demand shifts the demand curve right, raising the equilibrium price and quantity."),
    ("economics", "12", "Elasticity", "Price elasticity of demand equals the percentage change in quantity demanded divided by the percentage change in price. Greater than one is elastic, less than one is inelastic. Necessities such as rice tend to be inelastic."),
    ("economics", "13", "National income", "Gross domestic product measures the value of final goods and services produced in an economy in a period. It can be measured by the output, income and expenditure methods."),
    ("business-studies", "12", "SWOT analysis", "SWOT analysis identifies internal strengths and weaknesses and external opportunities and threats of an organization. It supports strategic planning by matching capabilities to the environment."),
    ("business-studies", "13", "Marketing mix", "The marketing mix has four Ps: product, price, place and promotion. Service businesses add people, process and physical evidence for a seven P model."),
]

QUESTIONS = {  # subject slug -> list of (concept name, type, content, marks)
    "accounting": [
        ("Accounting equation", "mcq", {"text": "Assets Rs. 500,000; Liabilities Rs. 200,000. What is Capital?",
         "options": ["Rs. 200,000", "Rs. 300,000", "Rs. 500,000", "Rs. 700,000"], "answer": 1,
         "explanation": "Capital = Assets - Liabilities = 500,000 - 200,000 = 300,000."}, 2),
        ("Journal entry", "mcq", {"text": "Goods bought for cash. Which entry is correct?",
         "options": ["Dr Cash, Cr Purchases", "Dr Purchases, Cr Cash", "Dr Purchases, Cr Capital", "Dr Cash, Cr Sales"],
         "answer": 1, "explanation": "Purchases (an expense of trading) increases with a debit; cash decreases with a credit."}, 2),
        ("Journal entry", "true_false", {"text": "In a journal entry, total debits always equal total credits.", "answer": True,
         "explanation": "This is the principle of double entry."}, 1),
        ("Trial balance", "numeric", {"text": "Trial balance debits total Rs. 84,500; credits total Rs. 82,900. What is the difference?",
         "answer": 1600, "tolerance": 0.01, "explanation": "84,500 - 82,900 = 1,600."}, 2),
        ("Adjusting entries", "numeric", {"text": "A machine costs Rs. 120,000, residual value Rs. 20,000, life 5 years. Annual straight-line depreciation?",
         "answer": 20000, "tolerance": 0.01, "explanation": "(120,000 - 20,000) / 5 = 20,000."}, 2),
        ("Ratio analysis", "numeric", {"text": "Current assets Rs. 300,000; current liabilities Rs. 150,000. Current ratio?",
         "answer": 2, "tolerance": 0.01, "explanation": "300,000 / 150,000 = 2.0."}, 2),
        ("Ledger posting", "fill_blank", {"text": "The account type with a normal debit balance that records money owed to us by customers is called ______ (two words).",
         "answers": ["trade receivables", "accounts receivable", "debtors"], "explanation": "Trade receivables (debtors)."}, 1),
        ("Financial statements", "structured", {"text": "Explain two differences between the income statement and the statement of financial position.",
         "model_answer": "The income statement reports performance (income and expenses) over a period; the statement of financial position reports assets, liabilities and capital at a point in time."}, 4),
    ],
    "economics": [
        ("Demand and supply", "mcq", {"text": "Demand increases, supply unchanged. What happens to equilibrium price?",
         "options": ["Falls", "Rises", "Unchanged", "Cannot tell"], "answer": 1,
         "explanation": "The demand curve shifts right so price and quantity rise."}, 2),
        ("Elasticity", "numeric", {"text": "Price rises 10% and quantity demanded falls 20%. Price elasticity of demand (absolute value)?",
         "answer": 2, "tolerance": 0.01, "explanation": "20% / 10% = 2, which is elastic."}, 2),
        ("Scarcity and choice", "true_false", {"text": "Opportunity cost is the value of the next best alternative given up.", "answer": True,
         "explanation": "That is the definition of opportunity cost."}, 1),
        ("National income", "mcq", {"text": "Which is NOT a method of measuring GDP?",
         "options": ["Output method", "Income method", "Expenditure method", "Savings method"], "answer": 3,
         "explanation": "GDP is measured by output, income and expenditure."}, 2),
    ],
    "business-studies": [
        ("SWOT analysis", "mcq", {"text": "Which of these is an EXTERNAL factor in a SWOT analysis?",
         "options": ["Skilled workforce", "Weak brand", "New competitor entering", "High debt"], "answer": 2,
         "explanation": "Threats and opportunities are external."}, 2),
        ("Marketing mix", "fill_blank", {"text": "The four Ps are product, price, promotion and ______.", "answers": ["place"],
         "explanation": "Place (distribution)."}, 1),
        ("PESTLE analysis", "true_false", {"text": "PESTLE analyses a firm's internal strengths and weaknesses.", "answer": False,
         "explanation": "PESTLE analyses the external macro environment."}, 1),
    ],
}


def seed(db: Session) -> None:
    seed_links(db)  # idempotent; also backfills existing databases
    if db.query(Subject).first():
        have = {(c.subject_slug, c.topic) for c in db.query(ContentChunk)}
        for slug, grade, topic, text in CHUNKS:  # backfill notes added after the database was first seeded
            if (slug, topic) not in have:
                rag.index_chunk(db, subject_slug=slug, grade=grade, topic=topic, text=text)
        db.commit()
        seed_curriculum(db)
        seed_predictions(db)
        return
    concepts: dict[str, Concept] = {}
    subjects: dict[str, Subject] = {}
    for (slug, name), modules in CURRICULUM.items():
        s = Subject(name=name, slug=slug)
        db.add(s)
        db.flush()
        subjects[slug] = s
        for mi, (mname, grade, topics) in enumerate(modules, 1):
            m = Module(subject_id=s.id, name=mname, order=mi, grade=grade)
            db.add(m)
            db.flush()
            for ti, (tname, cons) in enumerate(topics, 1):
                t = Topic(module_id=m.id, name=tname, order=ti)
                db.add(t)
                db.flush()
                for cname, desc in cons:
                    c = Concept(topic_id=t.id, name=cname, description=desc)
                    db.add(c)
                    concepts[cname] = c
                if tname in LESSONS:
                    db.add(Lesson(topic_id=t.id, name=tname, order=1, content_json=LESSONS[tname]))
                for cname, _ in cons:
                    if cname in LESSONS and cname != tname:
                        db.add(Lesson(topic_id=t.id, name=cname, order=2, content_json=LESSONS[cname]))
    db.flush()
    for c, p in PREREQS.items():
        db.add(ConceptPrerequisite(concept_id=concepts[c].id, prerequisite_concept_id=concepts[p].id))
    for slug, grade, topic, text in CHUNKS:
        rag.index_chunk(db, subject_slug=slug, grade=grade, topic=topic, text=text)
    for code, name, desc, icon in gamification.BADGES:
        db.add(Badge(code=code, name=name, description=desc, icon=icon))
    for slug, qs in QUESTIONS.items():
        ids = []
        for cname, qtype, content, marks in qs:
            q = Question(subject_id=subjects[slug].id, concept_id=concepts[cname].id if cname in concepts else None,
                         question_type=qtype, content_json=content, marks=marks)
            db.add(q)
            db.flush()
            ids.append(q.id)
        db.add(Assessment(title=f"{subjects[slug].name} sample practice paper", subject_id=subjects[slug].id,
                          assessment_type="past_paper", time_limit_minutes=60, question_ids=ids))
    db.commit()
    seed_curriculum(db)
    seed_predictions(db)


# Public demo logins, shown on the login page (frontend/lib/demo.ts must match). Local/demo use only: remove or
# change them, and set NEXT_PUBLIC_HIDE_DEMO=1 in the frontend, before any real deployment.
DEMO_USERS = [
    ("Demo Student", "demo.student@lms-demo.com", "student", "12"),
    ("Demo Teacher", "demo.teacher@lms-demo.com", "teacher", None),
]
DEMO_PASSWORD = "Demo@2026"
DEMO_PARENT = ("Demo Parent", "+94770000001")  # signs in with a phone code, linked to the demo student


DEMO_SCHOOL = "Demo College"
# (name, email, lessons this week, quiz scores this week, base mastery, streak, minutes studied)
DEMO_CLASSMATES = [
    ("Nimali Perera", "demo.nimali@lms-demo.com", 3, [85, 90, 78], 0.82, 6, 140),
    ("Tharushi Silva", "demo.tharushi@lms-demo.com", 4, [70, 88, 92], 0.78, 9, 190),
    ("Kasun Fernando", "demo.kasun@lms-demo.com", 2, [62, 55], 0.55, 2, 75),
    ("Ishan Wickramasinghe", "demo.ishan@lms-demo.com", 2, [58, 66], 0.5, 3, 80),
    ("Arun Kumar", "demo.arun@lms-demo.com", 1, [28, 35], 0.28, 1, 40),
    ("Dilini Jayawardena", "demo.dilini@lms-demo.com", 0, [], 0.25, 0, 0),
]


def seed_demo_users(db: Session) -> None:
    """Idempotent. Not part of seed() so tests and production-style seeding stay free of demo accounts.
    Creates the demo logins, a demo school and a small class with varied progress for the teacher dashboard."""
    school = db.query(School).filter_by(name=DEMO_SCHOOL).first()
    if not school:
        school = School(name=DEMO_SCHOOL)
        db.add(school)
        db.flush()
    for name, email, role, grade in DEMO_USERS:
        u = db.query(User).filter_by(email=email).first()
        if not u:
            u = User(name=name, email=email, password_hash=hash_secret(DEMO_PASSWORD), role=role, grade=grade, language="en")
            db.add(u)
        u.school_id = school.id
    db.flush()
    parent = db.query(User).filter_by(phone=DEMO_PARENT[1]).first()
    if not parent:
        parent = User(name=DEMO_PARENT[0], phone=DEMO_PARENT[1], role="parent", language="en")
        db.add(parent)
        db.flush()
    db.query(User).filter_by(email=DEMO_USERS[0][1]).update({"parent_id": parent.id})
    lessons = db.query(Lesson).order_by(Lesson.id).all()
    concepts = db.query(Concept).order_by(Concept.id).all()
    now = datetime.now(timezone.utc)
    def give_progress(u: User, n_lessons: int, scores: list[int], base: float, streak: int, minutes: int) -> None:
        per = max(1, minutes * 60 // max(1, n_lessons + len(scores)))
        for i in range(n_lessons):
            if lessons:
                db.add(ProgressEvent(user_id=u.id, lesson_id=lessons[i % len(lessons)].id, event_type="lesson_completed",
                                     time_spent_seconds=per, created_at=now - timedelta(hours=6 + 20 * i)))
                gamification.award_xp(db, u.id, 20, "lesson_completed")
        for i, sc in enumerate(scores):
            db.add(ProgressEvent(user_id=u.id, event_type="quiz_attempt", score=float(sc), time_spent_seconds=per,
                                 created_at=now - timedelta(hours=10 + 22 * i)))
            gamification.award_xp(db, u.id, int(sc / 4), "quiz_score")
        for i, c in enumerate(concepts):
            if scores or i % 3 == 0:  # the inactive student has barely touched anything
                level = min(0.97, max(0.1, base + ((i * 7) % 5 - 2) * 0.05))
                db.add(ConceptMastery(user_id=u.id, concept_id=c.id, mastery_level=level, attempts=2 + i % 3,
                                      consecutive_correct=3 if level > 0.7 else 0, last_assessed_at=now - timedelta(days=i % 5)))
        db.add(Streak(user_id=u.id, current_streak=streak, longest_streak=max(streak, 4), freezes_available=1))

    for name, email, n_lessons, scores, base, streak, minutes in DEMO_CLASSMATES:
        if db.query(User).filter_by(email=email).first():
            continue
        u = User(name=name, email=email, password_hash=hash_secret(DEMO_PASSWORD), role="student", grade="12",
                 language="en", school_id=school.id)
        db.add(u)
        db.flush()
        give_progress(u, n_lessons, scores, base, streak, minutes)
    # the demo student starts with a little activity, so a fresh demo looks lived-in and is not flagged as at risk
    demo = db.query(User).filter_by(email=DEMO_USERS[0][1]).first()
    if demo and not db.query(ProgressEvent).filter_by(user_id=demo.id).first():
        give_progress(demo, 2, [72, 80], 0.6, 3, 60)
    db.commit()


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed(session)
        seed_demo_users(session)
    print("Seeded (with demo logins).")
