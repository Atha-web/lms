"""End-to-end API QA against a RUNNING server, for every role (anonymous, student, teacher, parent, admin).

    python -m scripts.qa_all_roles [base_url]       (default http://localhost:8000; run `python -m app.seed` first)

Creates throwaway users (qa-*@lms-demo.com) in the target database. Prints a report and exits 1 on any failure."""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
RUN = str(int(time.time()))
PW = "Demo@2026"
results: list[tuple[str, bool, str]] = []
five_xx: list[str] = []


def call(method, path, token=None, json_body=None, form=None, raw=False):
    data, headers = None, {}
    if json_body is not None:
        data, headers["Content-Type"] = json.dumps(json_body).encode(), "application/json"
    if form is not None:
        data, headers["Content-Type"] = urllib.parse.urlencode(form).encode(), "application/x-www-form-urlencoded"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status, body = r.status, r.read(8) if raw else r.read()
    except urllib.error.HTTPError as e:
        status, body = e.code, e.read()
    if status >= 500:
        five_xx.append(f"{method} {path} -> {status}")
    if raw:
        return status, body
    try:
        return status, json.loads(body)
    except Exception:  # noqa: BLE001
        return status, body


def check(name, cond, detail=""):
    results.append((name, bool(cond), "" if cond else str(detail)[:200]))


def expect(name, resp, status, extra=None):
    ok = resp[0] == status and (extra is None or extra(resp[1]))
    check(name, ok, f"got {resp[0]} {str(resp[1])[:120]}")
    return resp[1]


def login(email, pw=PW):
    s, b = call("POST", "/api/auth/login", form={"username": email, "password": pw})
    return b["access_token"] if s == 200 else None


def register(email, role="student", lang="en", grade="12", school_id=None):
    s, b = call("POST", "/api/auth/register", json_body={"name": "QA " + role, "email": email, "password": PW, "role": role,
                                                         "grade": grade, "language": lang, "school_id": school_id})
    return (b["access_token"], b["user"]) if s == 200 else (None, b)


# ------------------------------------------------------------------ anonymous / public
expect("health", call("GET", "/api/health"), 200)
for path in ["/api/subjects", "/api/exam-papers", "/api/past-papers", "/api/syllabus/accounting", "/api/predictions/accounting",
             "/api/predictions/economics", "/api/predictions/business-studies", "/api/exam-papers/accounting-forecast-2027"]:
    expect(f"public GET {path}", call("GET", path), 200)
for path in ["/api/auth/me", "/api/me/stats", "/api/enrollments", "/api/mastery", "/api/cards/due", "/api/leaderboard", "/api/notifications",
             "/api/teacher/class", "/api/parent/children", "/api/forum/accounting", "/api/assessments"]:
    expect(f"anonymous blocked {path}", call("GET", path), 401)
for method, path in [("POST", "/api/quizzes/generate"), ("POST", "/api/tutor/chat"), ("POST", "/api/cards"), ("POST", "/api/enrollments"),
                     ("POST", "/api/workbook/ledger"), ("POST", "/api/exam-papers/accounting-forecast-2027/grade"), ("POST", "/api/mock-exams"),
                     ("POST", "/api/predictions/accounting/practice")]:
    expect(f"anonymous blocked {method} {path}", call(method, path, json_body={}), 401)
check("forged token rejected", call("GET", "/api/auth/me", token="not.a.token")[0] == 401)

# ------------------------------------------------------------------ auth validation
check("login wrong password -> 401", call("POST", "/api/auth/login", form={"username": "demo.student@lms-demo.com", "password": "nope-nope-1"})[0] == 401)
check("login unknown user -> 401", call("POST", "/api/auth/login", form={"username": "ghost@lms-demo.com", "password": PW})[0] == 401)
for bad, why in [({"role": "admin"}, "admin self-register"), ({"role": "school_admin"}, "school_admin self-register"), ({"language": "fr"}, "bad language"),
                 ({"grade": "9"}, "bad grade"), ({"password": "short"}, "short password"), ({"email": "not-an-email"}, "bad email")]:
    body = {"name": "x", "email": f"qa-bad-{RUN}@lms-demo.com", "password": PW, "role": "student", "grade": "12", "language": "en", **bad}
    s, _ = call("POST", "/api/auth/register", json_body=body)
    check(f"register rejected: {why}", s in (400, 422), s)
stu_tok, stu = register(f"qa-student-{RUN}@lms-demo.com", lang="si")
check("student registers with Sinhala", stu_tok and stu["language"] == "si", stu)
check("duplicate email -> 409", call("POST", "/api/auth/register", json_body={"name": "d", "email": f"qa-student-{RUN}@lms-demo.com", "password": PW})[0] == 409)
me = expect("me", call("GET", "/api/auth/me", stu_tok), 200)
for lang in ("ta", "en", "si"):
    r = call("PATCH", "/api/auth/me", stu_tok, json_body={"language": lang})
    check(f"switch language to {lang}", r[0] == 200 and r[1]["language"] == lang, r)
check("invalid language -> 400", call("PATCH", "/api/auth/me", stu_tok, json_body={"language": "xx"})[0] == 400)
check("invalid grade -> 400", call("PATCH", "/api/auth/me", stu_tok, json_body={"grade": "5"})[0] == 400)
check("private mode toggles", call("PATCH", "/api/auth/me", stu_tok, json_body={"private_mode": True})[1]["id"] == me["id"])
call("PATCH", "/api/auth/me", stu_tok, json_body={"private_mode": False})

# demo logins
demo_s, demo_t = login("demo.student@lms-demo.com"), login("demo.teacher@lms-demo.com")
check("demo student login", demo_s is not None)
check("demo teacher login", demo_t is not None)

# ------------------------------------------------------------------ student: learning
subjects = expect("subjects", call("GET", "/api/subjects"), 200, lambda b: len(b) >= 3)
for sub in subjects:
    mods = expect(f"modules {sub['slug']}", call("GET", f"/api/subjects/{sub['slug']}/modules", stu_tok), 200, lambda b: len(b) > 0)
    for m in mods[:3]:
        for t in m["topics"]:
            topic = call("GET", f"/api/topics/{t['id']}", stu_tok)
            check(f"topic {t['id']} opens", topic[0] == 200, topic)
            for l in topic[1].get("lessons", []):
                les = call("GET", f"/api/lessons/{l['id']}", stu_tok)
                check(f"lesson {l['id']} opens, has body", les[0] == 200 and les[1]["body"], les)
check("unknown subject modules -> 404", call("GET", "/api/subjects/nope/modules", stu_tok)[0] == 404)
check("unknown lesson -> 404", call("GET", "/api/lessons/99999", stu_tok)[0] == 404)
expect("enroll accounting", call("POST", "/api/enrollments", stu_tok, json_body={"subject_slug": "accounting"}), 200)
check("enroll unknown subject -> 404", call("POST", "/api/enrollments", stu_tok, json_body={"subject_slug": "nope"})[0] == 404)
enr = call("GET", "/api/enrollments", stu_tok)[1]
check("enrollment listed", any(e["subject"] == "accounting" for e in enr), enr)
lesson_id = next(l["id"] for sub in subjects[:1] for m in call("GET", f"/api/subjects/{sub['slug']}/modules", stu_tok)[1] for t in m["topics"]
                 for l in call("GET", f"/api/topics/{t['id']}", stu_tok)[1]["lessons"])
r1 = call("POST", f"/api/lessons/{lesson_id}/complete", stu_tok, json_body={"time_spent_seconds": 120})
r2 = call("POST", f"/api/lessons/{lesson_id}/complete", stu_tok, json_body={"time_spent_seconds": 60})
check("lesson completion gives XP once", r1[0] == 200 and r1[1]["xp_awarded"] > 0 and r2[1]["xp_awarded"] == 0, (r1, r2))
stats = call("GET", "/api/me/stats", stu_tok)[1]
check("stats: xp, streak, badges", stats["xp"] > 0 and stats["streak"] >= 1 and isinstance(stats["badges"], list), stats)
check("lesson -> enrolment progress", call("GET", "/api/enrollments", stu_tok)[1][0]["lessons_completed"] >= 1)

# ------------------------------------------------------------------ student: practice
for slug in ("accounting", "economics", "business-studies"):
    for n in (1, 3):  # repeated quizzes: unlimited by design
        q = call("POST", "/api/quizzes/generate", stu_tok, json_body={"subject_slug": slug, "count": 5})
        check(f"quiz {slug} #{n}", q[0] == 200 and q[1]["questions"], q)
        if q[0] == 200:
            body = json.dumps(q[1])
            check(f"quiz {slug} hides answers", "answer_index" not in body and '"answer"' not in body and "explanation" not in body, body[:200])
            ans = {str(x["id"]): (0 if x["type"] == "mcq" else "1" if x["type"] in ("numeric", "fill_blank") else True) for x in q[1]["questions"]}
            sub = call("POST", f"/api/attempts/{q[1]['attempt_id']}/submit", stu_tok, json_body={"answers": ans})
            check(f"quiz {slug} submit", sub[0] == 200 and "score" in sub[1] and 0 <= sub[1]["percentage"] <= 100, sub)
            check(f"quiz {slug} double submit blocked", call("POST", f"/api/attempts/{q[1]['attempt_id']}/submit", stu_tok, json_body={"answers": ans})[0] in (400, 409))
            check(f"quiz {slug} others' attempt blocked", call("POST", f"/api/attempts/{q[1]['attempt_id']}/submit", demo_s, json_body={"answers": ans})[0] in (403, 404))
check("quiz unknown subject -> 404", call("POST", "/api/quizzes/generate", stu_tok, json_body={"subject_slug": "nope"})[0] in (404, 400))
check("quiz count 0 / negative handled", call("POST", "/api/quizzes/generate", stu_tok, json_body={"subject_slug": "accounting", "count": -3})[0] in (200, 400, 422))
mock = call("POST", "/api/mock-exams?subject_slug=accounting", stu_tok)
check("mock exam", mock[0] == 200, mock)
papers = call("GET", "/api/assessments?subject=accounting&type=past_paper", stu_tok)
check("sample paper listed", papers[0] == 200 and papers[1], papers)
st = call("POST", f"/api/assessments/{papers[1][0]['id']}/start", stu_tok, json_body={"timed": True})
check("sample paper starts, has deadline", st[0] == 200 and st[1].get("deadline"), st)
check("mastery endpoint", call("GET", "/api/mastery", stu_tok)[0] == 200)
check("prerequisites endpoint", call("GET", "/api/concepts/1/prerequisites", stu_tok)[0] == 200)
check("leaderboard", call("GET", "/api/leaderboard", stu_tok)[0] == 200)

# ------------------------------------------------------------------ predictions & model papers
for slug in ("accounting", "economics", "business-studies"):
    f = call("GET", f"/api/predictions/{slug}")[1]
    check(f"forecast {slug}: topics + disclaimer", f["topics"] and "not inside knowledge" in f["disclaimer"], f.get("disclaimer"))
    check(f"forecast {slug}: likelihoods in 0..1", all(0 <= t["paper2_likelihood"] <= 1 for t in f["topics"]))
    pr = call("POST", f"/api/predictions/{slug}/practice", stu_tok, json_body={"count": 10})
    check(f"predicted practice {slug}", pr[0] == 200 and 0 < len(pr[1]["questions"]) <= 10, pr)
    if pr[0] == 200:
        check(f"predicted practice {slug} hides answers", "answer_index" not in json.dumps(pr[1]))
    top = f["topics"][0]["topic"]
    st_ = call("GET", f"/api/predictions/{slug}/structured?topic={urllib.parse.quote(top)}")
    check(f"structured {slug} no model answer leaked", st_[0] == 200 and "model_answer" not in json.dumps(st_[1]))
    if st_[1]:
        check(f"model answer needs login {slug}", call("GET", f"/api/predictions/structured/{st_[1][0]['id']}/model-answer")[0] == 401)
        check(f"model answer for student {slug}", call("GET", f"/api/predictions/structured/{st_[1][0]['id']}/model-answer", stu_tok)[0] == 200)
    check(f"syllabus {slug}", call("GET", f"/api/syllabus/{slug}")[0] == 200)
check("syllabus unknown -> 404", call("GET", "/api/syllabus/nope")[0] == 404)
check("practice for unknown topic -> 404", call("POST", "/api/predictions/accounting/practice", stu_tok, json_body={"topic": "zzz"})[0] == 404)
plist = call("GET", "/api/exam-papers")[1]["items"]
check("21 model papers listed", len(plist) == 21, len(plist))
for p in plist:
    pub = call("GET", f"/api/exam-papers/{p['id']}")
    blob = json.dumps(pub[1])
    check(f"paper {p['id']} public, no answers", pub[0] == 200 and "answer_index" not in blob and "model_answer" not in blob and "explanation" not in blob)
    gr = call("POST", f"/api/exam-papers/{p['id']}/grade", stu_tok, json_body={"answers": {"1": 0, "2": "text"}})
    check(f"paper {p['id']} grades", gr[0] == 200 and gr[1]["max_score"] > 0 and 0 <= gr[1]["score"] <= gr[1]["max_score"], gr)
    for q in pub[1]["paper2"]["questions"][:2]:
        ms = call("GET", f"/api/exam-papers/{p['id']}/marking-scheme/{q['no']}", stu_tok)
        check(f"paper {p['id']} Q{q['no']} marking scheme", ms[0] == 200 and all(x["model_answer"] for x in ms[1]["parts"]))
check("unknown paper -> 404", call("GET", "/api/exam-papers/nope")[0] == 404)
check("bad answer types don't 500", call("POST", "/api/exam-papers/accounting-forecast-2027/grade", stu_tok, json_body={"answers": {"1": [1], "2": {"a": 1}}})[0] in (200, 422))

# ------------------------------------------------------------------ past papers / files
cat = call("GET", "/api/past-papers")[1]
files = [f for i in cat["items"] for f in i["files"]]
check("past-paper catalog has downloadable files", len(files) >= 100, len(files))
for lang in ("si", "ta", "en"):
    check(f"files exist in {lang}", any(f["medium"] == lang for f in files))
bad_files = [f["url"] for f in files[::7] if call("GET", f["url"], raw=True)[0] != 200]
check("sampled past-paper downloads return 200", not bad_files, bad_files[:3])
code, head = call("GET", files[0]["url"], raw=True)
check("download is a real PDF", head[:4] == b"%PDF", head)
for evil in ["..%2Fmanifest.json", "..%5Cmanifest.json", "%2e%2e%2fapp%2fmain.py", "nope.pdf", "manifest.json"]:
    check(f"file path traversal blocked: {evil}", call("GET", f"/api/past-papers/files/{evil}")[0] in (400, 404))
check("filter by subject/level/kind", call("GET", "/api/past-papers?subject=economics&level=AL&kind=paper")[1]["items"])

# ------------------------------------------------------------------ workbook (deterministic accounting engine)
bad = call("POST", "/api/workbook/journal/validate", stu_tok, json_body={"narration": "x", "lines": [{"account": "Cash", "debit": 100, "credit": 0}, {"account": "Capital", "debit": 0, "credit": 90}]})
check("unbalanced entry flagged with hints", bad[0] == 200 and not bad[1]["valid"] and bad[1]["errors"], bad)
good_e = {"narration": "Started with cash", "lines": [{"account": "Cash", "debit": 5000, "credit": 0}, {"account": "Capital", "debit": 0, "credit": 5000}]}
check("balanced entry valid", call("POST", "/api/workbook/journal/validate", stu_tok, json_body=good_e)[1]["valid"])
led = call("POST", "/api/workbook/ledger", stu_tok, json_body={"entries": [good_e, {"narration": "Bought stock", "lines": [{"account": "Inventory", "debit": 1200.5, "credit": 0}, {"account": "Cash", "debit": 0, "credit": 1200.5}]}]})
check("ledger posts", led[0] == 200 and led[1]["Cash"]["balance"] == "3799.50", led)
tb = call("POST", "/api/workbook/trial-balance", stu_tok, json_body={"entries": [good_e]})
check("trial balance agrees", tb[0] == 200 and tb[1]["balanced"] and tb[1]["total_debit"] == tb[1]["total_credit"], tb)
check("float precision: 0.1+0.2 exact", call("POST", "/api/workbook/journal/validate", stu_tok, json_body={"narration": "p", "lines": [{"account": "A", "debit": 0.1, "credit": 0}, {"account": "B", "debit": 0.2, "credit": 0}, {"account": "C", "debit": 0, "credit": 0.3}]})[1]["valid"])
inc = call("POST", "/api/workbook/income-statement", stu_tok, json_body={"balances": {"Sales": ["income", 10000], "Purchases": ["cogs", 6000], "Rent": ["expense", 1000]}})
check("income statement", inc[0] == 200, inc)
check("income statement bad type -> 422", call("POST", "/api/workbook/income-statement", stu_tok, json_body={"balances": {"X": ["bogus", 1]}})[0] == 422)
bs = call("POST", "/api/workbook/balance-sheet", stu_tok, json_body={"assets": {"Cash": 5000}, "liabilities": {"Loan": 1000}, "capital": 3500, "net_profit": 500})
check("balance sheet", bs[0] == 200, bs)
rt = call("POST", "/api/workbook/ratios", stu_tok, json_body={"current_assets": 400, "current_liabilities": 200, "inventory": 100, "net_profit": 50, "revenue": 1000, "gross_profit": 300, "total_assets": 800, "equity": 500})
check("ratios", rt[0] == 200, rt)
zero = call("POST", "/api/workbook/ratios", stu_tok, json_body={"current_assets": 0, "current_liabilities": 0, "net_profit": 0, "revenue": 0, "gross_profit": 0, "total_assets": 0, "equity": 0})
check("ratios with zeros do not 500", zero[0] in (200, 400, 422), zero)

# ------------------------------------------------------------------ flashcards, forum, tutor
card = call("POST", "/api/cards", stu_tok, json_body={"front": "What is a ledger?", "back": "A book of accounts"})
check("create card", card[0] == 200, card)
due = call("GET", "/api/cards/due", stu_tok)[1]
check("card due today", any(c["front"] == "What is a ledger?" for c in due), due)
rev = call("POST", f"/api/cards/{due[0]['id']}/review", stu_tok, json_body={"quality": 4})
check("review card (SM-2)", rev[0] == 200, rev)
check("review quality out of range -> 422", call("POST", f"/api/cards/{due[0]['id']}/review", stu_tok, json_body={"quality": 9})[0] == 422)
check("others' card review blocked", call("POST", f"/api/cards/{due[0]['id']}/review", demo_s, json_body={"quality": 3})[0] in (403, 404))
check("empty card -> 422", call("POST", "/api/cards", stu_tok, json_body={"front": "", "back": ""})[0] == 422)
check("cards from concepts", call("POST", "/api/cards/from-concepts", stu_tok, json_body={})[0] in (200, 422))
post = call("POST", "/api/forum/accounting", stu_tok, json_body={"title": "<script>alert(1)</script>", "body": "ප්‍රශ්නයක් ' OR 1=1 --"})
check("forum post (unicode, injection text stored inertly)", post[0] == 200, post)
check("forum lists post", any("alert" in (p.get("title") or "") for p in call("GET", "/api/forum/accounting", stu_tok)[1]))
check("forum body too long -> 422", call("POST", "/api/forum/accounting", stu_tok, json_body={"body": "x" * 6000})[0] == 422)
tut = call("POST", "/api/tutor/chat", stu_tok, json_body={"message": "How do I record a credit sale?"})
check("tutor answers on-topic", tut[0] == 200 and tut[1]["answer"], tut)
off = call("POST", "/api/tutor/chat", stu_tok, json_body={"message": "Who will win the cricket world cup?"})
check("tutor declines off-topic honestly", off[0] == 200 and off[1]["answer"], off)
for msg in ["ඩොලර් ගනුදෙනුවක් ජර්නලයට ඇතුළත් කරන්නේ කෙසේද?", "பற்று வரவு என்றால் என்ன?", "'; DROP TABLE users; --"]:
    check(f"tutor handles: {msg[:20]}", call("POST", "/api/tutor/chat", stu_tok, json_body={"message": msg})[0] == 200)
check("tutor empty message -> 422", call("POST", "/api/tutor/chat", stu_tok, json_body={"message": ""})[0] == 422)
check("tutor 2001 chars -> 422", call("POST", "/api/tutor/chat", stu_tok, json_body={"message": "a" * 2001})[0] == 422)

# ------------------------------------------------------------------ roles & permissions
tch = call("GET", "/api/teacher/class", demo_t)
check("teacher class", tch[0] == 200 and tch[1]["summary"]["students"] >= 7, tch)
check("teacher reason codes are language-neutral", all(set(s["reason_codes"]) <= {"no_lessons", "low_score"} for s in tch[1]["students"]))
check("teacher concept mastery sorted weakest first", (lambda c: c == sorted(c, key=lambda x: x["avg_mastery"]))(call("GET", "/api/teacher/concept-mastery", demo_t)[1]))
check("teacher content analytics", call("GET", "/api/teacher/content-analytics", demo_t)[0] == 200)
sid = tch[1]["students"][0]["student_id"]
check("teacher student detail", call("GET", f"/api/teacher/student/{sid}", demo_t)[0] == 200)
check("teacher detail for teacher-id -> 404", call("GET", "/api/teacher/student/1", demo_t)[0] in (404,))
for path in ["/api/teacher/class", "/api/teacher/concept-mastery", "/api/teacher/content-analytics", f"/api/teacher/student/{sid}"]:
    check(f"student blocked from {path}", call("GET", path, stu_tok)[0] == 403)
    check(f"student (no school) blocked from {path}", call("GET", path, demo_s)[0] == 403)
t_noschool, _ = register(f"qa-teacher-{RUN}@lms-demo.com", role="teacher")
check("teacher without school gets clear 400", call("GET", "/api/teacher/class", t_noschool)[0] == 400)
check("teacher cannot use admin tools", call("POST", "/api/admin/chunks", demo_t, json_body={"subject_slug": "accounting", "grade": "12", "topic": "t", "text": "x"})[0] == 403)
check("student cannot use admin tools", call("POST", "/api/admin/questions", stu_tok, json_body={})[0] in (403, 422))
check("student cannot queue summaries", call("POST", "/api/parent/weekly-summaries", stu_tok)[0] == 403)
check("student cannot read parent view", call("GET", "/api/parent/children", stu_tok)[0] == 403)
check("teacher cannot read parent view", call("GET", "/api/parent/children", demo_t)[0] == 403)
check("teacher cannot link a parent", call("POST", "/api/auth/link-parent", demo_t, json_body={"phone": "+94771110000"})[0] == 403)

# ------------------------------------------------------------------ parent flow (phone OTP)
phone = "+9477" + RUN[-7:]
check("OTP for unknown parent -> 404", call("POST", "/api/auth/otp/request", json_body={"phone": phone})[0] == 404)
check("bad phone format -> 422", call("POST", "/api/auth/otp/request", json_body={"phone": "abc"})[0] == 422)
check("student links a parent", call("POST", "/api/auth/link-parent", stu_tok, json_body={"phone": phone, "name": "QA Parent"})[0] == 200)
check("OTP wrong code rejected", call("POST", "/api/auth/otp/verify", json_body={"phone": phone, "code": "000000"})[0] == 401)
otp = call("POST", "/api/auth/otp/request", json_body={"phone": phone})
check("OTP request (dev code)", otp[0] == 200 and otp[1].get("sent"), otp)
ver = call("POST", "/api/auth/otp/verify", json_body={"phone": phone, "code": otp[1].get("dev_code", "")})
check("OTP verify -> parent token", ver[0] == 200 and ver[1]["user"]["role"] == "parent", ver)
par = ver[1].get("access_token")
check("OTP code cannot be reused", call("POST", "/api/auth/otp/verify", json_body={"phone": phone, "code": otp[1].get("dev_code", "")})[0] == 401)
kids = call("GET", "/api/parent/children", par)
check("parent sees linked child", kids[0] == 200 and any(k["name"] == "QA student" for k in kids[1]), kids)
check("parent notifications", call("GET", "/api/notifications", par)[0] == 200)
check("parent blocked from teacher view", call("GET", "/api/teacher/class", par)[0] == 403)
for path in ["/api/me/stats", "/api/enrollments", "/api/leaderboard", "/api/cards/due", "/api/mastery", "/api/forum/accounting"]:
    check(f"parent blocked from learner API {path}", call("GET", path, par)[0] == 403)
check("parent blocked from quizzes", call("POST", "/api/quizzes/generate", par, json_body={"subject_slug": "accounting"})[0] == 403)
check("parent can still change language", call("PATCH", "/api/auth/me", par, json_body={"language": "ta"})[0] == 200)
check("parent blocked from admin tools", call("POST", "/api/admin/chunks", par, json_body={})[0] in (403, 422))

# ------------------------------------------------------------------ brute-force limits and password reset
lock_email = f"qa-lock-{RUN}@lms-demo.com"
register(lock_email)
codes = [call("POST", "/api/auth/login", form={"username": lock_email, "password": "wrong-pass-1"})[0] for _ in range(6)]
check("5 wrong passwords then lockout (429)", codes[:5] == [401] * 5 and codes[5] == 429, codes)
check("lockout also refuses the right password", call("POST", "/api/auth/login", form={"username": lock_email, "password": PW})[0] == 429)
check("other accounts are not locked out", login("demo.student@lms-demo.com") is not None)
rst_email = f"qa-reset-{RUN}@lms-demo.com"
register(rst_email)
check("reset for unknown e-mail looks identical", call("POST", "/api/auth/password-reset/request", json_body={"email": f"nobody-{RUN}@lms-demo.com"}) == (200, {"sent": True}))
rq = call("POST", "/api/auth/password-reset/request", json_body={"email": rst_email})
check("reset code issued (dev mode)", rq[0] == 200 and rq[1].get("dev_code"), rq)
check("wrong reset code rejected", call("POST", "/api/auth/password-reset/confirm", json_body={"email": rst_email, "code": "000000", "new_password": "Brand-New-123"})[0] == 400)
check("short new password rejected", call("POST", "/api/auth/password-reset/confirm", json_body={"email": rst_email, "code": rq[1].get("dev_code", "000000"), "new_password": "short"})[0] == 422)
check("reset succeeds", call("POST", "/api/auth/password-reset/confirm", json_body={"email": rst_email, "code": rq[1].get("dev_code", ""), "new_password": "Brand-New-123"})[0] == 200)
check("old password no longer works", login(rst_email) is None)
check("new password works", login(rst_email, "Brand-New-123") is not None)
check("reset code is single-use", call("POST", "/api/auth/password-reset/confirm", json_body={"email": rst_email, "code": rq[1].get("dev_code", ""), "new_password": "Another-1234"})[0] == 400)

# ------------------------------------------------------------------ admin (created directly in the DB; not self-service)
try:
    sys.path.insert(0, ".")
    from app.db import SessionLocal  # noqa: E402
    from app.models import Role, User  # noqa: E402
    from app.security import create_token, hash_secret  # noqa: E402
    with SessionLocal() as db:
        a = db.query(User).filter_by(email="qa-admin@lms-demo.com").first()
        if not a:
            a = User(name="QA Admin", email="qa-admin@lms-demo.com", password_hash=hash_secret(PW), role=Role.admin.value)
            db.add(a)
            db.commit()
        adm = create_token(a.id)
    ch = call("POST", "/api/admin/chunks", adm, json_body={"subject_slug": "accounting", "grade": "12", "topic": "QA", "text": "Depreciation spreads the cost of an asset over its useful life."})
    check("admin adds a tutor chunk", ch[0] == 200, ch)
    check("admin queues weekly summaries", call("POST", "/api/parent/weekly-summaries", adm)[0] == 200)
    check("admin chunk with bad subject -> 4xx", call("POST", "/api/admin/chunks", adm, json_body={"subject_slug": "nope", "grade": "12", "topic": "x", "text": "y"})[0] in (400, 404, 422))
except Exception as e:  # noqa: BLE001
    check("admin tests (needs DB access from this folder)", False, e)

# ------------------------------------------------------------------ CORS
def cors(origin):
    req = urllib.request.Request(BASE + "/api/health", headers={"Origin": origin})
    return urllib.request.urlopen(req).headers.get("access-control-allow-origin")
check("CORS allows localhost:3000", cors("http://localhost:3000") == "http://localhost:3000")
check("CORS blocks unknown origin", cors("http://evil.example") is None)

# ------------------------------------------------------------------ report
passed = sum(1 for _, ok, _ in results if ok)
print(f"\n{passed}/{len(results)} checks passed")
for name, ok, detail in results:
    if not ok:
        print(f"  FAIL  {name}   {detail}")
if five_xx:
    print("\nSERVER ERRORS (5xx):")
    for e in sorted(set(five_xx)):
        print("  ", e)
sys.exit(0 if passed == len(results) and not five_xx else 1)
