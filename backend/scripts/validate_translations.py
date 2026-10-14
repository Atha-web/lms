"""Checks the Sinhala/Tamil lesson translations in app/data/curriculum_i18n/.

  python -m scripts.validate_translations                       every file, report missing lessons too
  python -m scripts.validate_translations --stem accounting-12 --lang si   one file/language

For each translated lesson: same markup (## headings, - bullets, > example lines), the same numbers as the English
(digits stay ASCII so figures cannot drift), mostly written in the target script, and no HTML."""
import argparse
import json
import re
import sys
from collections import Counter

from app.curriculum import I18N, LANGS, files, load_translations

SCRIPT = {"si": (0x0D80, 0x0DFF), "ta": (0x0B80, 0x0BFF)}
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers(text: str) -> Counter:
    return Counter(n.replace(",", "").rstrip(".") for n in NUM.findall(text))


def markup(text: str) -> tuple[int, int, int]:
    lines = text.splitlines()
    return (sum(l.startswith("## ") for l in lines), sum(l.startswith("- ") for l in lines), sum(l.startswith(">") for l in lines))


def script_share(text: str, lang: str) -> float:
    lo, hi = SCRIPT[lang]
    letters = [c for c in text if c.isalpha()]
    return sum(lo <= ord(c) <= hi for c in letters) / len(letters) if letters else 0.0


def check(stem: str, lang: str, english: dict, slot: dict | None, require_all: bool) -> list[str]:
    out = []
    if slot is None:
        return [f"{stem}.{lang}: no translation file"] if require_all else []
    en_lessons = {l["title"]: l for m in english["modules"] for t in m["topics"] for l in t["lessons"]}
    for title, l in en_lessons.items():
        t = slot["lessons"].get(title)
        where = f"{stem}.{lang} / {title!r}"
        if t is None:
            if require_all:
                out.append(f"{where}: not translated")
            continue
        body = t.get("body", "")
        if not t.get("title", "").strip():
            out.append(f"{where}: empty title")
        if markup(body) != markup(l["body"]):
            out.append(f"{where}: markup differs {markup(body)} vs English {markup(l['body'])}")
        if numbers(body) != numbers(l["body"]):
            a, b = numbers(body), numbers(l["body"])
            out.append(f"{where}: numbers differ (missing {dict(b - a)}, extra {dict(a - b)})")
        if script_share(body, lang) < 0.55:
            out.append(f"{where}: only {script_share(body, lang):.0%} of letters are in the target script")
        if re.search(r"<[a-zA-Z/][^>]*>", body):
            out.append(f"{where}: contains HTML")
        if len(body.split()) < 0.4 * len(l["body"].split()):
            out.append(f"{where}: looks truncated ({len(body.split())} words vs {len(l['body'].split())})")
    for title in slot["lessons"]:
        if title not in en_lessons:
            out.append(f"{stem}.{lang}: unknown lesson {title!r} (use the exact English title as the key)")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stem")
    ap.add_argument("--lang", choices=LANGS)
    ap.add_argument("--allow-missing", action="store_true", help="do not report lessons that are not translated yet")
    a = ap.parse_args()
    tr = load_translations()
    problems, done, total = [], 0, 0
    for f in files():
        if a.stem and f.stem != a.stem:
            continue
        english = json.loads(f.read_text(encoding="utf-8"))
        for lang in ([a.lang] if a.lang else LANGS):
            slot = tr.get((f.stem, lang))
            n = sum(len(t["lessons"]) for m in english["modules"] for t in m["topics"])
            total += n
            done += len([k for k in (slot or {"lessons": {}})["lessons"]])
            problems += check(f.stem, lang, english, slot, require_all=not a.allow_missing)
    print(f"{done}/{total} lesson translations present in {I18N.name}, {len(problems)} problems")
    for p in problems:
        print(" -", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
