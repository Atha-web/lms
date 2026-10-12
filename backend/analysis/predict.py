import json, math, re, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
exec(open("backtest.py", encoding="utf-8").read().split("for subj in")[0])  # reuse load()
BACKTEST = {"accounting": (80, 42, 55), "business-studies": (83, 61, 49), "economics": (87, 53, 52)}
out = {"generated": "2026-10-12", "target": "next exam after the 2026 papers", "subjects": {}}
for subj in ("accounting", "business-studies", "economics"):
    P = load(subj); ys = sorted(P); recent = [y for y in ys if y >= 2019][-8:]
    topics = set().union(*(set(P[y]["p2"]) | set(P[y]["p1"]) for y in ys))
    rows = []
    for t in topics:
        w = {y: math.exp(-0.2 * (ys[-1] - y)) for y in recent}
        p2 = (sum(w[y] for y in recent if t in P[y]["p2"]) + 0.5) / (sum(w.values()) + 1)   # Laplace-smoothed, recency weighted
        p1ys = [y for y in recent if sum(P[y]["p1"].values())]
        p1 = sum(w[y] * P[y]["p1"][t] for y in p1ys) / sum(w[y] for y in p1ys)
        half = len(recent) // 2
        newer = sum(1 for y in recent[half:] if t in P[y]["p2"]) / max(1, len(recent[half:]))
        older = sum(1 for y in recent[:half] if t in P[y]["p2"]) / max(1, len(recent[:half]))
        trend = "rising" if newer - older >= 0.25 else "falling" if older - newer >= 0.25 else "steady"
        last = max((y for y in ys if t in P[y]["p2"]), default=None)
        rows.append(dict(topic=t, paper2_likelihood=round(p2, 2), paper1_expected_questions=round(p1, 1),
                         trend=trend, last_in_paper2=last,
                         band="very likely" if p2 >= .8 else "likely" if p2 >= .55 else "possible" if p2 >= .3 else "unlikely"))
    rows.sort(key=lambda r: (-r["paper2_likelihood"], -r["paper1_expected_questions"]))
    slots = {y: {q: P[y]["slots"][q] for q in sorted(P[y]["slots"])} for y in ys[-6:]}
    b = BACKTEST[subj]
    out["subjects"][subj] = dict(years_analysed=ys, topics=rows, recent_paper2_structure=slots,
        backtest=dict(paper2_topic_overlap_pct=b[0], slot_hit_pct=b[1], same_as_last_year_baseline_pct=b[2]))
    print(subj, collections.Counter(r["band"] for r in rows))
json.dump(out, open("predictions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
