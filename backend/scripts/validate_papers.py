"""Validate app/data/papers/*.json: python -m scripts.validate_papers"""
import json
import sys
from pathlib import Path

from app.exampapers import PAPER_DIR, problems

ROOT = Path(__file__).resolve().parent.parent
vocab = {s: set(json.loads((ROOT / "analysis" / f"{s}.json").read_text(encoding="utf-8"))["vocabulary"])
         for s in ("accounting", "business-studies", "economics")}
from app.curriculum import files  # noqa: E402

for f in files():  # O/L papers use the lesson topic names as their vocabulary
    spec = json.loads(f.read_text(encoding="utf-8"))
    vocab.setdefault(spec["subject"], set()).update(t["name"] for m in spec["modules"] for t in m["topics"])
bad = []
for f in sorted(PAPER_DIR.glob("*.json")):
    p = json.loads(f.read_text(encoding="utf-8"))
    errs = problems(p, vocab[p["subject"]])
    p1, p2 = p["paper1"]["questions"], p["paper2"]["questions"]
    print(f"{p['id']}: P1 {len(p1)} items/{sum(q['marks'] for q in p1)} marks, P2 {len(p2)}x{p2[0]['marks']} answer "
          f"{p['paper2']['answer_n']}{'  ERRORS: ' + str(len(errs)) if errs else ''}")
    bad += errs
print("\n".join(bad) or "all valid")
sys.exit(1 if bad else 0)
