"""Derive the exam *structure* (paper format, marks per slot, question types, command words, topic mix) from the
per-question tables in <subject>.json and write ../app/data/exam_blueprints.json. Own-words data only."""
import collections
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
RECENT = range(2019, 2027)
STOP = {"of", "and", "the", "a", "an", "to", "for", "in", "on", "with", "by", "from", "or"}


def qno(q: str) -> str:
    return re.match(r"\d+", q).group(0)


def build(slug: str) -> dict:
    papers = {p["year"]: p for p in json.loads((HERE / f"{slug}.json").read_text(encoding="utf-8"))["papers"]}
    out = {"paper1": {}, "paper2": {}}
    # Paper I: item count, marks, kinds, topic mix (average per paper over recent years that have Paper I)
    p1 = [(y, [i for i in p["items"] if i["paper"] == "I"]) for y, p in papers.items() if y in RECENT]
    p1 = [(y, it) for y, it in p1 if it]
    kinds = collections.Counter(i["kind"] for _, it in p1 for i in it)
    topics = collections.Counter(i["topic"] for _, it in p1 for i in it)
    n = len(p1)
    out["paper1"] = {
        "papers_used": [y for y, _ in p1],
        "items_per_paper": round(sum(len(it) for _, it in p1) / n, 1),
        "marks_per_item": collections.Counter(i["marks"] for _, it in p1 for i in it).most_common(3),
        "kind_mix": {k: round(v / n, 1) for k, v in kinds.most_common()},
        "topic_mix": {k: round(v / n, 1) for k, v in topics.most_common(25)},
        "example_descs": {t: [i["desc"] for _, it in p1[-3:] for i in it if i["topic"] == t][:3] for t in list(topics)[:12]},
    }
    # Paper II: per-question total marks, parts, kinds, topics; slot patterns
    slots: dict[str, dict] = collections.defaultdict(lambda: {"marks": [], "parts": [], "kinds": collections.Counter(), "topics": collections.Counter()})
    years = []
    for y, p in sorted(papers.items()):
        if y not in RECENT:
            continue
        its = [i for i in p["items"] if i["paper"] == "II" and i.get("marks") is not None]
        if not its:
            continue
        years.append(y)
        by = collections.defaultdict(list)
        for i in its:
            by[qno(i["q"])].append(i)
        for q, lst in by.items():
            s = slots[q]
            s["marks"].append(sum(i["marks"] for i in lst))
            s["parts"].append(len(lst))
            s["kinds"].update(i["kind"] for i in lst)
            s["topics"].update(i["topic"] for i in lst)
    out["paper2"] = {"years_used": years, "slots": {
        q: {"avg_total_marks": round(sum(s["marks"]) / len(s["marks"]), 1), "avg_parts": round(sum(s["parts"]) / len(s["parts"]), 1),
            "present_in_years": len(s["marks"]), "kinds": dict(s["kinds"].most_common(3)),
            "top_topics": dict(s["topics"].most_common(4))} for q, s in sorted(slots.items(), key=lambda kv: int(kv[0]))}}
    # example descriptions per kind from the latest year, to show the *style* of sub-parts (own words)
    latest = max(y for y in years)
    out["paper2"]["latest_year_outline"] = [
        {"q": i["q"], "marks": i["marks"], "kind": i["kind"], "topic": i["topic"], "desc": i["desc"]}
        for i in papers[latest]["items"] if i["paper"] == "II"]
    words = collections.Counter(w.lower() for p in papers.values() for i in p["items"]
                                for w in re.findall(r"[A-Za-z]+", i["desc"].split(" ")[0]))
    out["common_opening_words"] = [w for w, _ in words.most_common(15)]
    return out


if __name__ == "__main__":
    res = {s: build(s) for s in ("accounting", "business-studies", "economics")}
    dest = HERE.parent / "app" / "data" / "exam_blueprints.json"
    dest.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    for s, b in res.items():
        print(s, "P1", b["paper1"]["items_per_paper"], b["paper1"]["kind_mix"], "| P2 slots", {q: (v["avg_total_marks"], v["avg_parts"]) for q, v in b["paper2"]["slots"].items()})
