import json, math, collections, sys
sys.stdout.reconfigure(encoding="utf-8")
LAST = 2026
out = {}
for subj in ("accounting", "business-studies", "economics"):
    d = json.load(open(f"{subj}.json", encoding="utf-8"))
    years = sorted(p["year"] for p in d["papers"])
    p1 = collections.defaultdict(lambda: collections.Counter())   # topic -> year -> mcq count
    p2 = collections.defaultdict(lambda: collections.Counter())   # topic -> year -> paper II parts
    p1n, p2n, lowq = collections.Counter(), collections.Counter(), collections.Counter()
    for p in d["papers"]:
        y = p["year"]
        for it in p["items"]:
            (p1 if it["paper"] == "I" else p2)[it["topic"]][y] += 1
            (p1n if it["paper"] == "I" else p2n)[y] += 1
    topics = set(p1) | set(p2)
    rows = []
    for t in topics:
        w = lambda y: math.exp(-0.18 * (LAST - y))
        s1 = sum(w(y) * c / max(1, p1n[y]) for y, c in p1[t].items()) / sum(w(y) for y in years if p1n[y])
        s2 = sum(w(y) * c / max(1, p2n[y]) for y, c in p2[t].items()) / sum(w(y) for y in years if p2n[y])
        recent = [y for y in years if y >= LAST - 9]
        rate2 = sum(1 for y in recent if p2[t][y]) / len(recent)
        rate1 = sum(1 for y in recent if p1[t][y]) / len(recent)
        yrs2 = sorted(y for y in p2[t])
        gap = LAST - yrs2[-1] if yrs2 else None
        gaps = [b - a for a, b in zip(yrs2, yrs2[1:])]
        avg_gap = sum(gaps) / len(gaps) if gaps else None
        due = 1.0 if (gap is not None and avg_gap and gap >= avg_gap) else 0.0
        score = 0.45 * s2 + 0.35 * s1 + 0.1 * rate2 + 0.1 * due * 0.2   # share-weighted, small overdue bump
        rows.append(dict(topic=t, score=round(score, 4), p1_share=round(s1, 3), p2_share=round(s2, 3),
                         p2_rate10y=round(rate2, 2), p1_rate10y=round(rate1, 2), last_p2=yrs2[-1] if yrs2 else None,
                         years_since_p2=gap, avg_gap=round(avg_gap, 1) if avg_gap else None,
                         p1_per_year=round(sum(p1[t].values()) / max(1, len([y for y in years if p1n[y]])), 2)))
    rows.sort(key=lambda r: -r["score"])
    out[subj] = rows
    print("\n==", subj, "years:", years)
    print(f"{'topic':50} score  P1/yr  P2rate  lastP2 gap")
    for r in rows[:14]:
        print(f"{r['topic'][:50]:50} {r['score']:.3f} {r['p1_per_year']:5}  {r['p2_rate10y']:5}   {r['last_p2']}  {r['years_since_p2']}")
json.dump(out, open("trend.json", "w", encoding="utf-8"), indent=1)
