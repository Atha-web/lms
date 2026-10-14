"""Checks the lesson files in app/data/curriculum/. Run: python -m scripts.validate_curriculum [-v]"""
import json
import re
import sys

from app.curriculum import files

MIN_WORDS, MAX_WORDS = 220, 750


def check(path) -> list[str]:
    out = []
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"{path.name}: not valid JSON ({e})"]
    if spec.get("subject") not in ("accounting", "economics", "business-studies", "ol-business-accounting"):
        out.append(f"{path.name}: unknown subject {spec.get('subject')!r}")
    if spec.get("grade") not in ("OL", "12", "13"):
        out.append(f"{path.name}: grade must be OL, 12 or 13")
    seen = set()
    for m in spec.get("modules", []):
        if not m.get("name") or not m.get("topics"):
            out.append(f"{path.name}: module without name/topics")
        for t in m.get("topics", []):
            if not t.get("name") or not t.get("lessons"):
                out.append(f"{path.name}: topic {t.get('name')!r} has no lessons")
            for l in t.get("lessons", []):
                title, body = l.get("title", ""), l.get("body", "")
                where = f"{path.name} / {title!r}"
                if not 3 <= len(title) <= 120:
                    out.append(f"{where}: title length")
                if title in seen:
                    out.append(f"{where}: duplicate title in file")
                seen.add(title)
                n = len(body.split())
                if not MIN_WORDS <= n <= MAX_WORDS:
                    out.append(f"{where}: {n} words (want {MIN_WORDS}-{MAX_WORDS})")
                if re.search(r"<[a-zA-Z/][^>]*>", body):
                    out.append(f"{where}: contains HTML")
                if body.count("\n## ") + body.startswith("## ") < 2:
                    out.append(f"{where}: needs at least two '## ' headings")
                if not re.search(r"^> ", body, re.M):
                    out.append(f"{where}: needs a worked example ('> ' lines)")
                if not 5 <= int(l.get("minutes", 0)) <= 30:
                    out.append(f"{where}: minutes must be 5-30")
    return out


if __name__ == "__main__":
    problems, total = [], 0
    for f in files():
        problems += check(f)
        spec = json.loads(f.read_text(encoding="utf-8"))
        n = sum(len(t["lessons"]) for m in spec["modules"] for t in m["topics"])
        total += n
        if "-v" in sys.argv:
            print(f"{f.name}: {n} lessons")
    print(f"{len(files())} files, {total} lessons, {len(problems)} problems")
    for p in problems:
        print(" -", p)
    sys.exit(1 if problems else 0)
