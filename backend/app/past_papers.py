"""Past-paper link catalog for govdoc.lk (checked 2026-10-12). Each paper page was fetched and only pages that
exist are listed. `media` records which medium buttons (si = Sinhala, ta = Tamil, en = English) the page actually
offers; availability differs per year and many years are Sinhala-only. The PDFs are downloaded separately by scripts/download_past_papers.py into storage/ (git-ignored)."""
from sqlalchemy.orm import Session

from .models import PastPaperLink

BASE = "https://govdoc.lk"
AL = "G.C.E. Advance Level Exam"

# subject slug -> (display name, {year: media offered on the paper page})
AL_PAPERS = {
    "accounting": ("Accounting", {
        2026: "si", 2025: "si", 2024: "si,ta", 2023: "si,ta,en", 2022: "si,ta,en", 2021: "si,ta,en",
        2020: "si,ta,en", 2019: "si,ta", 2018: "si,ta,en", 2017: "si", 2016: "si,en", 2015: "si,ta",
        2013: "si", 2012: "si", 2011: "si", 2010: "si"}),
    "business-studies": ("Business Studies", {
        2026: "si", 2025: "si", 2024: "si,ta", 2023: "si,en", 2022: "si,ta,en", 2021: "si,ta,en",
        2020: "si,ta,en", 2019: "si,ta,en", 2018: "si,ta,en", 2017: "si,ta,en", 2016: "si,ta,en",
        2015: "si,ta,en", 2014: "si", 2013: "si", 2012: "si", 2010: "si"}),
    "economics": ("Economics", {
        2026: "si", 2025: "si", 2024: "si,en", 2023: "si", 2022: "si,en", 2021: "si", 2020: "si,en",
        2019: "si,ta,en", 2018: "si,ta,en", 2017: "si", 2016: "si,en", 2015: "si", 2014: "si", 2013: "si",
        2012: "si", 2010: "si"}),
}
# per-year category (archive) pages shown on the listings
AL_ARCHIVES = {
    "accounting": [2010, 2011, 2012, 2013, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026],
    "business-studies": [2010, *range(2012, 2027)],
    "economics": [2010, *range(2012, 2027)],
}
OL_SLUG = "ol-business-accounting"
# (url year suffix, display year, media)
OL_PAPERS = [("2025", 2025, "si,ta,en"), ("2024-2025", 2025, "si"), ("2023", 2023, "si,ta,en"), ("2022", 2022, "si"),
             ("2021", 2021, "si"), ("2020", 2020, "si"), ("2019", 2019, "si,ta,en"), ("2018", 2018, "si,ta,en"),
             ("2017", 2017, "si,ta,en"), ("2016", 2016, "si,ta,en"), ("2015", 2015, "si,ta,en"), ("2014", 2014, "si"),
             ("2013", 2013, "si"), ("2010", 2010, "si")]
OL_TEXTBOOK = f"{BASE}/page/business-accounting-studies-text-book-english"
# NIE teacher guides (Grade 12/13); every guide page offers Sinhala, Tamil and English
TEACHER_GUIDES = [(g, slug, name) for g in (12, 13) for slug, name in
                  (("accounting", "Accounting"), ("business-studies", "Business Studies"), ("economics", "Economics"))]


def catalog() -> list[dict]:
    rows = []
    for slug, (name, years) in AL_PAPERS.items():
        for y, media in years.items():
            rows.append(dict(subject_slug=slug, level="AL", year=y, kind="paper", media=media,
                             title=f"{AL} {y} {name} Past Papers",
                             url=f"{BASE}/gce-advance-level-exam-{y}-{slug}-past-papers"))
    for slug, years in AL_ARCHIVES.items():
        name = AL_PAPERS[slug][0]
        for y in years:
            rows.append(dict(subject_slug=slug, level="AL", year=y, kind="year_archive", media="",
                             title=f"{y} {AL} {name} Past Papers (archive)",
                             url=f"{BASE}/category/past-papers/gce-advance-level-exam/{slug}/{y}"))
    for suffix, year, media in OL_PAPERS:
        label = "2024 (2025)" if suffix == "2024-2025" else suffix
        rows.append(dict(subject_slug=OL_SLUG, level="OL", year=year, kind="paper", media=media,
                         title=f"G.C.E. Ordinary Level Exam {label} Business & Accounting Studies Past Papers",
                         url=f"{BASE}/gce-ordinary-level-exam-{suffix}-business-accounting-studies-past-papers"))
    rows.append(dict(subject_slug=OL_SLUG, level="OL", year=0, kind="textbook", media="en",
                     title="O/L Business & Accounting Studies textbook (English medium)",
                     url=OL_TEXTBOOK))
    for grade, slug, name in TEACHER_GUIDES:
        rows.append(dict(subject_slug=slug, level="AL", year=0, kind="teacher_guide", media="si,ta,en",
                         title=f"Grade {grade} {name} Teacher Guide",
                         url=f"{BASE}/grade-{grade}-{slug}-teacher-guide"))
    return rows


def seed_links(db: Session) -> int:
    """Insert new links and refresh title/media of existing ones."""
    existing = {r.url: r for r in db.query(PastPaperLink)}
    added = 0
    for r in catalog():
        row = existing.get(r["url"])
        if row:
            row.title, row.media = r["title"], r["media"]
        else:
            db.add(PastPaperLink(**r))
            added += 1
    return added
