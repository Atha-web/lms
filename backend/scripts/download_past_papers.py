"""Download every document in the past-paper catalog to storage/past_papers/ (git-ignored) and write manifest.json.

Run from backend/:  python -m scripts.download_past_papers
Idempotent: files already on disk are skipped. The files are government material (copyright held by the Department
of Examinations / NIE / EPD); they are kept on local disk only and must not be committed."""
import json
import re
import time
import urllib.request
from pathlib import Path

from app.past_papers import catalog

OUT = Path(__file__).resolve().parent.parent / "storage" / "past_papers"
UA = {"User-Agent": "Mozilla/5.0"}
MEDIA = {"sinhala": "si", "tamil": "ta", "english": "en"}
BTN = re.compile(r'href="(https://govdoc\.lk/view\?id=\d+&amp;fid=\w+)"[^>]*>\s*<div[^>]*>\s*<button[^>]*>([^<]*)')
ROW = re.compile(r'text-start">([^<]+)</div>.*?href="(https://govdoc\.lk/view\?id=\d+&amp;fid=\w+)"', re.S)  # textbook pages: one row per grade
PDF = re.compile(r"https://govdoc\.nyc3\.cdn\.digitaloceanspaces\.com/[^\"' <>]+\.pdf")


def get(url: str, binary: bool = False):
    err = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                d = r.read()
                return d if binary else d.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2)
    print("FAIL", url, err)
    return None


def stem(row: dict) -> str:
    if row["kind"] == "teacher_guide":
        return "guide-" + row["url"].rsplit("/", 1)[1].replace("-teacher-guide", "")
    if row["kind"] == "textbook":
        return f"{row['subject_slug']}-textbook"
    return f"{row['subject_slug']}-{'2024-2025' if '2024-2025' in row['url'] else row['year']}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((OUT / "manifest.json").read_text()) if (OUT / "manifest.json").exists() else {}
    for row in catalog():
        if row["kind"] == "year_archive":
            continue
        page = get(row["url"])
        if not page:
            continue
        links = BTN.findall(page) or [(h, l) for l, h in ROW.findall(page)]
        for href, label in links:
            medium = MEDIA.get(label.strip().lower(), re.sub(r"\W+", "-", label.strip().lower()))
            name = f"{stem(row)}-{medium}.pdf"
            if (OUT / name).exists():
                manifest[name] = row["url"]
                continue
            view = get(href.replace("&amp;", "&"))
            m = PDF.search(view or "")
            data = get(m.group(0), binary=True) if m else None
            if data and data[:4] == b"%PDF":
                (OUT / name).write_bytes(data)
                manifest[name] = row["url"]
                print("ok", name, len(data) // 1024, "KB", flush=True)
            else:
                print("no pdf", name, flush=True)
            time.sleep(0.4)
        (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
