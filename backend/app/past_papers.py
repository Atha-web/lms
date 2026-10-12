"""Past-paper link catalog for govdoc.lk (checked 2026-10-12). Each A/L paper page was probed with an HTTP
request and only pages that returned 200 are listed. Each paper page offers Sinhala, Tamil and English buttons
(per the site); the files behind those buttons were not opened or verified."""
from sqlalchemy.orm import Session

from .models import PastPaperLink

BASE = "https://govdoc.lk"
AL = "G.C.E. Advance Level Exam"

# specific paper listings: subject -> years
AL_PAPERS = {
    "accounting": ("Accounting", [*range(2026, 2014, -1), *range(2013, 2009, -1)]),
    "business-studies": ("Business Studies", list(range(2026, 2011, -1)) + [2010]),
    "economics": ("Economics", list(range(2026, 2011, -1)) + [2010]),
}
# per-year category pages shown on the listings
AL_ARCHIVES = {
    "accounting": [2010, 2011, 2012, 2013, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026],
    "business-studies": [2010, *range(2012, 2027)],
    "economics": [2010, *range(2012, 2027)],
}
OL_PAPER_YEARS = [2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2013, 2010]
OL_SLUG = "ol-business-accounting"


def catalog() -> list[dict]:
    rows = []
    for slug, (name, years) in AL_PAPERS.items():
        for y in years:
            rows.append(dict(subject_slug=slug, level="AL", year=y, kind="paper", media="si,ta,en",
                             title=f"{AL} {y} {name} Past Papers",
                             url=f"{BASE}/gce-advance-level-exam-{y}-{name.lower().replace(' ', '-')}-past-papers"))
    for slug, years in AL_ARCHIVES.items():
        name = AL_PAPERS[slug][0]
        for y in years:
            rows.append(dict(subject_slug=slug, level="AL", year=y, kind="year_archive",
                             title=f"{y} {AL} {name} Past Papers (archive)",
                             url=f"{BASE}/category/past-papers/gce-advance-level-exam/{slug}/{y}"))
    for y in OL_PAPER_YEARS:
        suffix = "2024-2025" if y == 2024 else str(y)
        rows.append(dict(subject_slug=OL_SLUG, level="OL", year=2025 if y == 2024 else y, kind="paper", media="si,ta,en",
                         title=f"G.C.E. Ordinary Level Exam {'2024 (2025)' if y == 2024 else y} Business & Accounting Studies Past Papers",
                         url=f"{BASE}/gce-ordinary-level-exam-{suffix}-business-accounting-studies-past-papers"))
    return rows


def seed_links(db: Session) -> int:
    have = {u for (u,) in db.query(PastPaperLink.url)}
    new = [PastPaperLink(**r) for r in catalog() if r["url"] not in have]
    db.add_all(new)
    return len(new)
