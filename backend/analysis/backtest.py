import json, math, re, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
def load(subj):
    d = json.load(open(f"{subj}.json", encoding="utf-8"))
    P = {}
    for p in d["papers"]:
        slots = collections.defaultdict(list); p1 = collections.Counter(); p2topics = set()
        for it in p["items"]:
            if it["paper"] == "I": p1[it["topic"]] += 1
            else:
                m = re.match(r"\d+", str(it["q"]))
                if m: slots[int(m.group())].append(it["topic"])
                p2topics.add(it["topic"])
        P[p["year"]] = dict(slots={q: max(set(t), key=t.count) for q, t in slots.items()}, p1=p1, p2=p2topics)
    return P
def predict_topics(P, upto, decay=0.25):
    ys = [y for y in P if y < upto]; sc = collections.Counter()
    for y in ys:
        w = math.exp(-decay * (max(ys) - y))
        for t in P[y]["p2"]: sc[t] += w
    return [t for t, _ in sc.most_common()]
def predict_slot(P, upto, q, decay=0.25):
    ys = [y for y in P if y < upto and q in P[y]["slots"]]; sc = collections.Counter()
    for y in ys: sc[P[y]["slots"][q]] += math.exp(-decay * (max(ys) - y))
    return sc.most_common(1)[0][0] if sc else None
for subj in ("accounting", "business-studies", "economics"):
    P = load(subj); test = [y for y in sorted(P) if y >= 2018]
    hit = tot = 0; k_hits = collections.Counter(); naive = 0
    for y in test:
        prior = [z for z in P if z < y]
        if not prior: continue
        actual = P[y]["p2"]; n = len(actual)
        pred = predict_topics(P, y)[:n]
        k_hits["topic-set overlap@n"] += len(set(pred) & actual) / n
        # slot-level
        for q, t in P[y]["slots"].items():
            guess = predict_slot(P, y, q); tot += 1; hit += (guess == t)
            last = P[max(prior)]["slots"].get(q); naive += (last == t)
    print(f"{subj}: years tested {len(test)}; Paper II topic-set overlap {k_hits['topic-set overlap@n']/len(test):.0%}; "
          f"slot prediction {hit}/{tot} = {hit/tot:.0%}; 'same as last year' baseline {naive}/{tot} = {naive/tot:.0%}")
