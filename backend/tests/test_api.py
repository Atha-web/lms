from tests.conftest import register


def test_auth_flow_and_role_restrictions(client):
    h, user = register(client)
    assert client.get("/api/auth/me", headers=h).json()["email"] == "stu@example.com"
    assert client.post("/api/auth/register", json={"name": "x", "email": "stu@example.com",
                                                   "password": "password123"}).status_code == 409
    assert client.post("/api/auth/register", json={"name": "x", "email": "adm@example.com", "password": "password123",
                                                   "role": "admin"}).status_code == 400
    r = client.post("/api/auth/login", data={"username": "stu@example.com", "password": "password123"})
    assert r.status_code == 200
    assert client.post("/api/auth/login", data={"username": "stu@example.com", "password": "wrong"}).status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/admin/chunks", headers=h, json={}).status_code == 403


def test_lesson_completion_awards_xp_once(client):
    h, _ = register(client)
    mods = client.get("/api/subjects/accounting/modules").json()
    topic = client.get(f"/api/topics/{mods[0]['topics'][0]['id']}", headers=h).json()
    lid = topic["lessons"][0]["id"]
    first = client.post(f"/api/lessons/{lid}/complete", headers=h, json={"time_spent_seconds": 300}).json()
    again = client.post(f"/api/lessons/{lid}/complete", headers=h, json={}).json()
    assert first["xp_awarded"] == 10 and "first_lesson" in first["new_badges"]
    assert again["xp_awarded"] == 0
    stats = client.get("/api/me/stats", headers=h).json()
    assert stats["xp"] == 10 and stats["streak"] == 1


def test_past_paper_grading_and_answer_secrecy(client):
    h, _ = register(client)
    papers = client.get("/api/assessments?subject=accounting&type=past_paper", headers=h).json()
    started = client.post(f"/api/assessments/{papers[0]['id']}/start", headers=h, json={"timed": False}).json()
    for q in started["questions"]:
        assert "answer" not in q and "explanation" not in q
    answers = {}
    for q in started["questions"]:
        if q["type"] == "mcq":
            answers[q["id"]] = 1
        elif q["type"] == "numeric":
            answers[q["id"]] = 1600 if "difference" in q["text"] else 20000 if "depreciation" in q["text"] else 2
    res = client.post(f"/api/attempts/{started['attempt_id']}/submit", headers=h, json={"answers": answers}).json()
    assert res["max_score"] == 16 and res["score"] > 0 and res["xp_awarded"] >= 0
    reviewed = [r for r in res["results"] if not r["correct"] and r.get("review")]
    assert reviewed and all(r["review"]["correct_answer"] and r["review"]["why"] for r in reviewed)
    assert all("review" not in r for r in res["results"] if r["correct"])
    assert client.post(f"/api/attempts/{started['attempt_id']}/submit", headers=h,
                       json={"answers": {}}).status_code == 409
    # everything is free: the same paper can be retaken
    assert client.post(f"/api/assessments/{papers[0]['id']}/start", headers=h).status_code == 200


def test_other_users_cannot_submit_my_attempt(client):
    h1, _ = register(client, "a@example.com")
    h2, _ = register(client, "b@example.com")
    papers = client.get("/api/assessments", headers=h1).json()
    att = client.post(f"/api/assessments/{papers[0]['id']}/start", headers=h1).json()["attempt_id"]
    assert client.post(f"/api/attempts/{att}/submit", headers=h2, json={"answers": {}}).status_code == 404


def test_quizzes_and_mock_exams_are_unlimited(client):
    h, _ = register(client)
    for _ in range(8):
        assert client.post("/api/quizzes/generate", headers=h,
                           json={"subject_slug": "accounting", "count": 3}).status_code == 200
    assert client.post("/api/mock-exams?subject_slug=economics", headers=h).status_code == 200
    assert "is_premium" not in client.get("/api/auth/me", headers=h).json()
    assert client.get("/api/billing/plans", headers=h).status_code == 404


def test_mastery_updates_after_submission(client):
    h, _ = register(client)
    quiz = client.post("/api/quizzes/generate", headers=h, json={"subject_slug": "economics", "count": 4}).json()
    client.post(f"/api/attempts/{quiz['attempt_id']}/submit", headers=h,
                json={"answers": {q["id"]: 0 for q in quiz["questions"] if q["type"] == "mcq"}})
    assert client.get("/api/mastery", headers=h).json()


def test_workbook_endpoints(client):
    h, _ = register(client)
    entry = {"lines": [{"account": "Cash", "debit": 100}, {"account": "Capital", "credit": 90}]}
    r = client.post("/api/workbook/journal/validate", headers=h, json=entry).json()
    assert not r["valid"] and r["hints"]
    good = {"entries": [{"lines": [{"account": "Cash", "debit": 100}, {"account": "Capital", "credit": 100}]}]}
    tb = client.post("/api/workbook/trial-balance", headers=h, json=good).json()
    assert tb["balanced"]
    assert "balanced_books" in [b["code"] for b in client.get("/api/me/stats", headers=h).json()["badges"]]
    bad = {"entries": [entry]}
    assert client.post("/api/workbook/ledger", headers=h, json=bad).status_code == 422
    rt = client.post("/api/workbook/ratios", headers=h, json={
        "current_assets": 300, "current_liabilities": 150, "net_profit": 20, "revenue": 200,
        "gross_profit": 80, "total_assets": 400, "equity": 250}).json()
    assert rt["current_ratio"] == "2.00" and rt["net_profit_margin_pct"] == "10.00"


def test_spaced_repetition_cards(client):
    h, _ = register(client)
    cid = client.post("/api/cards", headers=h, json={"front": "GDP?", "back": "Total output"}).json()["id"]
    assert len(client.get("/api/cards/due", headers=h).json()) == 1
    r = client.post(f"/api/cards/{cid}/review", headers=h, json={"quality": 5}).json()
    assert r["interval_days"] == 1
    assert client.get("/api/cards/due", headers=h).json() == []


def test_tutor_chat_persists_session(client):
    h, _ = register(client)
    r = client.post("/api/tutor/chat", headers=h, json={"message": "How does depreciation work?"}).json()
    assert r["agent"] == "accounting" and r["session_id"]
    r2 = client.post("/api/tutor/chat", headers=h, json={"message": "and elasticity of demand?",
                                                          "session_id": r["session_id"]})
    assert r2.status_code == 200 and r2.json()["agent"] == "economics"


def test_parent_otp_and_dashboard(client):
    h, student = register(client)
    assert client.post("/api/auth/otp/request", json={"phone": "+94771234567"}).status_code == 404
    assert client.post("/api/auth/link-parent", headers=h, json={"phone": "+94771234567"}).json()["linked"]
    code = client.post("/api/auth/otp/request", json={"phone": "+94771234567"}).json()["dev_code"]
    assert client.post("/api/auth/otp/verify", json={"phone": "+94771234567", "code": "000000x"}).status_code == 401
    tok = client.post("/api/auth/otp/verify", json={"phone": "+94771234567", "code": code}).json()["access_token"]
    ph = {"Authorization": f"Bearer {tok}"}
    assert client.get("/api/parent/children", headers=ph).json()[0]["today"] == {
        "date": client.get("/api/parent/children", headers=ph).json()[0]["today"]["date"], "lessons": [], "quizzes": []}
    topic_id = client.get("/api/subjects/accounting/modules").json()[0]["topics"][0]["id"]
    lesson = client.get(f"/api/topics/{topic_id}", headers=h).json()["lessons"][0]
    client.post(f"/api/lessons/{lesson['id']}/complete", headers=h, json={"time_spent_seconds": 60})
    client.post(f"/api/lessons/{lesson['id']}/complete", headers=h, json={})  # a repeat is listed once
    quiz = client.post("/api/quizzes/generate", headers=h, json={"subject_slug": "accounting", "count": 3}).json()
    client.post(f"/api/attempts/{quiz['attempt_id']}/submit", headers=h, json={"answers": {}})
    kids = client.get("/api/parent/children", headers=ph).json()
    assert kids[0]["student_id"] == student["id"]
    today = kids[0]["today"]
    assert [l["name"] for l in today["lessons"]] == [lesson["name"]]
    assert len(today["quizzes"]) == 1 and today["quizzes"][0]["pct"] == 0 and today["quizzes"][0]["max_score"] > 0
    assert client.post("/api/tutor/chat", headers=ph, json={"message": "hi"}).status_code == 403
    assert client.get("/api/parent/children", headers=h).status_code == 403


def test_teacher_class_view_and_leaderboard_privacy(client, db_session):
    from app.models import School
    with db_session() as db:
        db.add(School(name="Test College"))
        db.commit()
    th, _ = register(client, "t@example.com", role="teacher", school_id=1)
    h1, _ = register(client, "s1@example.com", school_id=1)
    h2, _ = register(client, "s2@example.com", school_id=1)
    klass = client.get("/api/teacher/class", headers=th).json()
    assert len(klass["students"]) == 2 and klass["at_risk_count"] == 2
    assert client.get("/api/teacher/class", headers=h1).status_code == 403
    assert len(client.get("/api/leaderboard", headers=h1).json()["entries"]) == 2
    client.patch("/api/auth/me", headers=h2, json={"private_mode": True})
    assert len(client.get("/api/leaderboard", headers=h1).json()["entries"]) == 1
    assert client.get("/api/leaderboard", headers=h2).json()["entries"] == []


def test_forum(client):
    h, _ = register(client)
    assert client.post("/api/forum/accounting", headers=h, json={"title": "Q", "body": "Help?"}).status_code == 200
    assert client.get("/api/forum/accounting", headers=h).json()[0]["title"] == "Q"


def test_past_paper_link_catalog(client):
    r = client.get("/api/past-papers?subject=accounting&level=AL&kind=paper").json()
    assert {i["year"] for i in r["items"]} == set(range(2015, 2027)) | {2013, 2012, 2011, 2010}
    media = {i["year"]: i["media"] for i in r["items"]}
    assert media[2023] == ["si", "ta", "en"] and media[2025] == ["si"] and media[2019] == ["si", "ta"]
    book = client.get("/api/past-papers?kind=textbook").json()["items"]
    assert len(book) == 1 and book[0]["level"] == "OL"
    guides = client.get("/api/past-papers?kind=teacher_guide").json()["items"]
    assert len(guides) == 6 and all(g["media"] == ["si", "ta", "en"] for g in guides)
    assert all(i["url"].startswith("https://govdoc.lk/") for i in r["items"]) and r["notice"]
    ol = client.get("/api/past-papers?level=OL").json()["items"]
    assert ol and all(i["subject"] == "ol-business-accounting" for i in ol)
    assert len({i["url"] for i in client.get("/api/past-papers").json()["items"]}) == len(
        client.get("/api/past-papers").json()["items"])


def test_predictions_forecast_and_practice(client):
    h, _ = register(client)
    f = client.get("/api/predictions/accounting").json()
    assert "not inside knowledge" in f["disclaimer"] and f["backtest"]["paper2_topic_overlap_pct"] >= 70
    top = f["topics"][0]
    assert top["band"] == "very likely" and top["practice_questions"] >= 5
    assert all(0 <= t["paper2_likelihood"] <= 1 for t in f["topics"])
    run = client.post("/api/predictions/accounting/practice", headers=h, json={"topic": top["topic"], "count": 5}).json()
    assert run["questions"] and all("answer" not in q and "explanation" not in q for q in run["questions"])
    assert all(q["topic"] == top["topic"] and q["type"] != "structured" for q in run["questions"])
    res = client.post(f"/api/attempts/{run['attempt_id']}/submit", headers=h, json={"answers": {}}).json()
    assert res["score"] == 0 and len(res["results"]) == len(run["questions"])
    st = client.get(f"/api/predictions/economics/structured?topic=Demand%20%26%20supply%20%2F%20equilibrium").json()
    assert st and "model_answer" not in st[0]
    assert "model_answer" in client.get(f"/api/predictions/structured/{st[0]['id']}/model-answer", headers=h).json()
    assert client.post("/api/predictions/economics/practice", headers=h, json={"topic": "Nope"}).status_code == 404
    # ordinary quizzes draw on the whole bank (seed, forecast and model-paper items) but never on structured ones
    quiz = client.post("/api/quizzes/generate", headers=h, json={"subject_slug": "accounting", "count": 20}).json()
    assert len(quiz["questions"]) == 20 and all(q["type"] != "structured" for q in quiz["questions"])
    assert all("answer" not in q and "explanation" not in q for q in quiz["questions"])
    # a second quiz prefers questions not seen before
    first = {q["id"] for q in quiz["questions"]}
    client.post(f"/api/attempts/{quiz['attempt_id']}/submit", headers=h, json={"answers": {}})
    second = client.post("/api/quizzes/generate", headers=h, json={"subject_slug": "accounting", "count": 20}).json()
    assert not first & {q["id"] for q in second["questions"]}


def test_predicted_questions_are_well_formed_and_correct_on_submission(client):
    h, _ = register(client)
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).parent.parent / "app" / "data" / "predicted_questions.json").read_text(encoding="utf-8"))
    assert {k: len(v) for k, v in data.items()} == {"accounting": 60, "business-studies": 70, "economics": 70}
    # answering every auto-gradable question with its stored key scores full marks
    for slug in data:
        run = client.post(f"/api/predictions/{slug}/practice", headers=h, json={"count": 30}).json()
        key = {}
        for item in data[slug]:
            c = item["content"]
            key[(item["topic"], c["text"])] = c.get("answer", c.get("answers", [None])[0] if "answers" in c else None)
        submitted = {q["id"]: key[(q["topic"], q["text"])] for q in run["questions"]}
        res = client.post(f"/api/attempts/{run['attempt_id']}/submit", headers=h, json={"answers": submitted}).json()
        assert res["percentage"] == 100, (slug, [r for r in res["results"] if not r["correct"]])


def test_syllabus_structure(client):
    r = client.get("/api/syllabus/accounting").json()
    assert {"12", "13"} <= set(r["grades"]) and r["notes"]
    assert client.get("/api/syllabus/notes").status_code == 404


def test_past_paper_files(client):
    items = client.get("/api/past-papers?subject=accounting&kind=paper").json()["items"]
    assert items and all("files" in i for i in items)
    assert client.get("/api/past-papers/files/nope.pdf").status_code == 404
    assert client.get("/api/past-papers/files/..%2Fmanifest.json").status_code == 404


def test_exam_papers_valid_secret_and_graded(client):
    import json
    from pathlib import Path
    from app.exampapers import load_all, problems
    root = Path(__file__).resolve().parent.parent
    for p in load_all().values():
        if p["subject"].startswith("ol-"):  # O/L papers use the lesson topic names
            from app.curriculum import files
            vocab = {t["name"] for f in files() for m in json.loads(f.read_text(encoding="utf-8"))["modules"] for t in m["topics"]}
        else:
            vocab = set(json.loads((root / "analysis" / f"{p['subject']}.json").read_text(encoding="utf-8"))["vocabulary"])
        assert problems(p, vocab) == [], p["id"]
    items = client.get("/api/exam-papers").json()["items"]
    if not items:
        return
    pid = items[0]["id"]
    paper = client.get(f"/api/exam-papers/{pid}").json()
    blob = json.dumps(paper)
    assert "answer_index" not in blob and "model_answer" not in blob and "explanation" not in blob
    h, _ = register(client, "papers@example.com")
    first_mcq = next(q for q in paper["paper1"]["questions"] if q["type"] == "mcq")
    full = load_all()[pid]["paper1"]["questions"]
    right = next(q for q in full if q["no"] == first_mcq["no"])["answer_index"]
    r = client.post(f"/api/exam-papers/{pid}/grade", json={"answers": {str(first_mcq["no"]): right}}, headers=h).json()
    assert r["score"] == first_mcq["marks"]
    assert client.get(f"/api/exam-papers/{pid}/marking-scheme/{paper['paper2']['questions'][0]['no']}", headers=h).status_code == 200
    assert client.post(f"/api/exam-papers/{pid}/grade", json={"answers": {}}).status_code == 401


def test_teacher_dashboard_data_and_school_isolation(client, db_session):
    from app.models import School
    from app.seed import seed_demo_users
    with db_session() as db:
        db.add(School(name="Other College"))
        db.commit()
        seed_demo_users(db)
        seed_demo_users(db)  # idempotent
    r = client.post("/api/auth/login", data={"username": "demo.teacher@lms-demo.com", "password": "Demo@2026"})
    th = {"Authorization": f"Bearer {r.json()['access_token']}"}
    klass = client.get("/api/teacher/class", headers=th).json()
    assert klass["summary"]["students"] == len(klass["students"]) == 7  # demo student + 6 classmates
    risky = {s["name"]: s for s in klass["students"] if s["at_risk"]}
    assert "Arun Kumar" in risky and risky["Arun Kumar"]["reasons"] and risky["Arun Kumar"]["reason_codes"] == ["low_score"]
    weakest = client.get("/api/teacher/concept-mastery", headers=th).json()
    assert weakest and weakest == sorted(weakest, key=lambda c: c["avg_mastery"])
    sid = next(s["student_id"] for s in klass["students"] if s["name"] == "Arun Kumar")
    detail = client.get(f"/api/teacher/student/{sid}", headers=th).json()
    assert detail["student"]["name"] == "Arun Kumar" and detail["mastery"]
    # a teacher from another school cannot see this student
    oh, _ = register(client, "other-t@example.com", role="teacher", school_id=1)  # "Other College"
    assert client.get(f"/api/teacher/student/{sid}", headers=oh).status_code == 404
    sh, _ = register(client, "plain-student@example.com")
    assert client.get("/api/teacher/concept-mastery", headers=sh).status_code == 403


def test_quiz_with_several_questions_on_one_concept_for_a_new_student(client, db_session):
    """Regression: first-time mastery rows were created twice in one submission and hit the UNIQUE constraint (HTTP 500)."""
    from app.models import Question
    h, _ = register(client, "multi-concept@example.com")
    with db_session() as db:
        q = db.query(Question).filter(Question.concept_id.isnot(None)).first()
        same = db.query(Question).filter_by(concept_id=q.concept_id).all()
        assert len(same) >= 1
        for i in range(2):  # guarantee at least three questions on the same concept
            db.add(Question(subject_id=q.subject_id, concept_id=q.concept_id, question_type="true_false",
                            content_json={"text": f"extra {i}", "answer": True, "explanation": "x"}, marks=1))
        db.commit()
    qz = client.post("/api/quizzes/generate", headers=h, json={"subject_slug": "accounting", "count": 30}).json()
    ans = {str(x["id"]): (0 if x["type"] == "mcq" else True) for x in qz["questions"]}
    r = client.post(f"/api/attempts/{qz['attempt_id']}/submit", headers=h, json={"answers": ans})
    assert r.status_code == 200, r.text


def test_parent_accounts_cannot_use_learner_apis(client, db_session):
    sh, _ = register(client, "child@example.com")
    client.post("/api/auth/link-parent", headers=sh, json={"phone": "+94770001111"})
    code = client.post("/api/auth/otp/request", json={"phone": "+94770001111"}).json()["dev_code"]
    ph = {"Authorization": f"Bearer {client.post('/api/auth/otp/verify', json={'phone': '+94770001111', 'code': code}).json()['access_token']}"}
    assert client.get("/api/parent/children", headers=ph).status_code == 200
    assert client.get("/api/notifications", headers=ph).status_code == 200
    assert client.patch("/api/auth/me", headers=ph, json={"language": "ta"}).status_code == 200
    for method, path, body in [("POST", "/api/quizzes/generate", {"subject_slug": "accounting"}), ("GET", "/api/me/stats", None),
                               ("GET", "/api/leaderboard", None), ("POST", "/api/cards", {"front": "a", "back": "b"}),
                               ("POST", "/api/tutor/chat", {"message": "hi"}), ("GET", "/api/enrollments", None),
                               ("POST", "/api/exam-papers/accounting-forecast-2027/grade", {"answers": {}}),
                               ("POST", "/api/workbook/ledger", {"entries": []}), ("GET", "/api/forum/accounting", None)]:
        r = client.request(method, path, headers=ph, json=body)
        assert r.status_code == 403, (path, r.status_code)


def test_login_lockout_after_repeated_failures_and_success_resets(client):
    from app import ratelimit
    ratelimit.reset_all()
    register(client, "lock@example.com")
    for _ in range(5):
        assert client.post("/api/auth/login", data={"username": "lock@example.com", "password": "wrong-wrong-1"}).status_code == 401
    r = client.post("/api/auth/login", data={"username": "lock@example.com", "password": "password123"})
    assert r.status_code == 429 and "Retry-After" in r.headers  # even the right password is refused while locked
    ratelimit.reset_all()
    assert client.post("/api/auth/login", data={"username": "lock@example.com", "password": "wrong-wrong-1"}).status_code == 401
    assert client.post("/api/auth/login", data={"username": "lock@example.com", "password": "password123"}).status_code == 200
    # failures are per e-mail: another account is unaffected
    for _ in range(5):
        client.post("/api/auth/login", data={"username": "lock@example.com", "password": "wrong-wrong-1"})
    register(client, "other@example.com")
    assert client.post("/api/auth/login", data={"username": "other@example.com", "password": "password123"}).status_code == 200
    ratelimit.reset_all()


def test_otp_code_guessing_is_limited(client):
    from app import ratelimit
    ratelimit.reset_all()
    sh, _ = register(client, "kid2@example.com")
    client.post("/api/auth/link-parent", headers=sh, json={"phone": "+94770002222"})
    client.post("/api/auth/otp/request", json={"phone": "+94770002222"})
    for _ in range(5):
        assert client.post("/api/auth/otp/verify", json={"phone": "+94770002222", "code": "000000"}).status_code == 401
    assert client.post("/api/auth/otp/verify", json={"phone": "+94770002222", "code": "000000"}).status_code == 429
    ratelimit.reset_all()


def test_password_reset_flow(client):
    from app import ratelimit
    ratelimit.reset_all()
    register(client, "forgot@example.com")
    unknown = client.post("/api/auth/password-reset/request", json={"email": "nobody@example.com"}).json()
    assert unknown == {"sent": True}  # no hint whether the address exists
    code = client.post("/api/auth/password-reset/request", json={"email": "forgot@example.com"}).json()["dev_code"]
    assert client.post("/api/auth/password-reset/confirm", json={"email": "forgot@example.com", "code": "000000", "new_password": "BrandNew-123"}).status_code == 400
    assert client.post("/api/auth/password-reset/confirm", json={"email": "forgot@example.com", "code": code, "new_password": "short"}).status_code == 422
    ok = client.post("/api/auth/password-reset/confirm", json={"email": "forgot@example.com", "code": code, "new_password": "BrandNew-123"})
    assert ok.status_code == 200
    assert client.post("/api/auth/login", data={"username": "forgot@example.com", "password": "password123"}).status_code == 401
    assert client.post("/api/auth/login", data={"username": "forgot@example.com", "password": "BrandNew-123"}).status_code == 200
    reuse = client.post("/api/auth/password-reset/confirm", json={"email": "forgot@example.com", "code": code, "new_password": "Another-1234"})
    assert reuse.status_code == 400  # a code works once
    ratelimit.reset_all()


def test_notes_crud_search_and_privacy(client):
    h, _ = register(client)
    n = client.post("/api/notes", headers=h, json={"title": "Depreciation", "body": "Straight line = (cost - residual) / life", "subject_slug": "accounting"}).json()
    assert n["id"] and client.get("/api/notes", headers=h).json()[0]["title"] == "Depreciation"
    assert client.get("/api/notes?q=residual", headers=h).json() and not client.get("/api/notes?q=zzz", headers=h).json()
    up = client.put(f"/api/notes/{n['id']}", headers=h, json={"title": "Dep", "body": "x", "pinned": True}).json()
    assert up["title"] == "Dep" and up["pinned"]
    h2, _ = register(client, "other@example.com")  # another learner cannot see, change or delete it
    assert client.get("/api/notes", headers=h2).json() == []
    assert client.put(f"/api/notes/{n['id']}", headers=h2, json={"title": "x"}).status_code == 404
    assert client.delete(f"/api/notes/{n['id']}", headers=h2).status_code == 404
    assert client.delete(f"/api/notes/{n['id']}", headers=h).status_code == 200 and client.get("/api/notes", headers=h).json() == []
    assert client.get("/api/notes").status_code == 401


def test_lesson_completion_state_progress_and_next(client):
    h, _ = register(client, "done@example.com")
    topic_id = client.get("/api/subjects/accounting/modules").json()[0]["topics"][0]["id"]
    lessons = client.get(f"/api/topics/{topic_id}", headers=h).json()["lessons"]
    lid = lessons[0]["id"]
    assert lessons[0]["completed"] is False
    first = client.get(f"/api/lessons/{lid}", headers=h).json()
    assert first["completed"] is False and first["next"] and first["next"]["id"] != lid
    r = client.post(f"/api/lessons/{lid}/complete", headers=h, json={"time_spent_seconds": 30}).json()
    assert r["first_time"] is True and r["xp_awarded"] > 0
    assert client.get(f"/api/lessons/{lid}", headers=h).json()["completed"] is True
    assert client.get(f"/api/topics/{topic_id}", headers=h).json()["lessons"][0]["completed"] is True
    prog = client.get("/api/subjects/accounting/progress", headers=h).json()
    assert prog[str(topic_id)]["done"] == 1 and prog[str(topic_id)]["total"] >= 1
    assert any(e["subject"] == "accounting" and e["lessons_completed"] == 1 for e in client.get("/api/enrollments", headers=h).json())
    again = client.post(f"/api/lessons/{lid}/complete", headers=h, json={}).json()
    assert again["first_time"] is False and again["xp_awarded"] == 0


def test_ol_has_the_same_features(client):
    h, _ = register(client, "ol@example.com", grade="OL")
    slug = "ol-business-accounting"
    assert slug in [s["slug"] for s in client.get("/api/subjects").json()]
    assert client.get(f"/api/subjects/{slug}/modules").json()
    quiz = client.post("/api/quizzes/generate", headers=h, json={"subject_slug": slug, "count": 10}).json()
    assert len(quiz["questions"]) == 10 and all("answer" not in q for q in quiz["questions"])
    mock = client.post(f"/api/mock-exams?subject_slug={slug}", headers=h).json()
    assert mock["time_limit_minutes"] == 60 and 0 < mock["question_count"] <= 40
    papers = client.get(f"/api/exam-papers?subject={slug}").json()["items"]
    assert len(papers) == 4 and all(p["subject"] == slug for p in papers)
    # the tutor answers an O/L learner from the O/L notes
    r = client.post("/api/tutor/chat", headers=h, json={"message": "What is the difference between needs and wants?"}).json()
    assert r["sources"] and any("eeds" in s for s in r["sources"])


def test_lessons_are_served_in_the_learners_language(client):
    mods = client.get("/api/subjects/accounting/modules?lang=si").json()
    en_mods = client.get("/api/subjects/accounting/modules").json()
    assert any(0x0D80 <= ord(c) <= 0x0DFF for m in mods for c in m["name"])
    assert any(a["name"] != b["name"] for a, b in zip(mods, en_mods))  # translated module names
    for lang, lo, hi in (("si", 0x0D80, 0x0DFF), ("ta", 0x0B80, 0x0BFF)):
        h, _ = register(client, f"{lang}@example.com", language=lang)
        topic_id = next(t["id"] for m in en_mods for t in m["topics"] if t["name"] == "The trial balance")
        topic = client.get(f"/api/topics/{topic_id}", headers=h).json()
        lesson = client.get(f"/api/lessons/{topic['lessons'][0]['id']}", headers=h).json()
        assert lang in lesson["languages"] and "en" in lesson["languages"]
        assert any(lo <= ord(c) <= hi for c in lesson["name"]) and any(lo <= ord(c) <= hi for c in lesson["body"])
        assert "\n## " in "\n" + lesson["body"]  # markup survived translation
    h, _ = register(client, "en@example.com", language="en")
    en = client.get(f"/api/lessons/{topic['lessons'][0]['id']}", headers=h).json()
    assert en["name"].isascii()


def test_learn_lists_only_topics_with_lessons(client):
    h, _ = register(client, "learn@example.com")
    for slug in ("accounting", "economics", "business-studies", "ol-business-accounting"):
        mods = client.get(f"/api/subjects/{slug}/modules").json()
        assert mods
        for m in mods:
            assert m["topics"], m["name"]
            for t in m["topics"]:
                assert client.get(f"/api/topics/{t['id']}", headers=h).json()["lessons"], (slug, t["name"])


def test_account_tasks_generate_check_and_reveal(client):
    h, _ = register(client, "tasks@example.com")
    cat = client.get("/api/tasks", headers=h).json()
    assert {c["level"] for c in cat} == {"OL", "AL"} and len(cat) >= 10
    assert any(c["band"] for c in cat if c["level"] == "AL")
    for c in cat:
        new = client.post("/api/tasks/new", headers=h, json={"kind": c["kind"]}).json()
        task, seed = new["task"], new["seed"]
        assert task["scenario"] and task["parts"] and "answer" not in str(task)
        assert all(cell.get("i", True) is True for p in task["parts"] for r in p["rows"] for cell in r["cells"])  # inputs carry no expected values
        wrong = client.post("/api/tasks/check", headers=h, json={"kind": c["kind"], "seed": seed, "answers": {}}).json()
        assert wrong["max_score"] == task["marks"] and not wrong["all_correct"]
        sol = client.post("/api/tasks/reveal", headers=h, json={"kind": c["kind"], "seed": seed}).json()
        answers = {f"p{i}": {k: str(v) for k, v in part["values"].items()} for i, part in enumerate(sol["parts"])}
        right = client.post("/api/tasks/check", headers=h, json={"kind": c["kind"], "seed": seed, "answers": answers}).json()
        assert right["all_correct"] and right["score"] == right["max_score"]
    # the same seed gives the same task, a different seed different numbers
    a = client.post("/api/tasks/new", headers=h, json={"kind": "final-accounts", "seed": 5}).json()
    assert a == client.post("/api/tasks/new", headers=h, json={"kind": "final-accounts", "seed": 5}).json()
    assert a["task"]["scenario"] != client.post("/api/tasks/new", headers=h, json={"kind": "final-accounts", "seed": 6}).json()["task"]["scenario"]
    assert client.post("/api/tasks/new", headers=h, json={"kind": "nope"}).status_code == 404
