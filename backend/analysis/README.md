# Past-paper topic analysis

Inputs: `accounting.json`, `business-studies.json`, `economics.json`. Each records, per year (2010-2026), the syllabus
topic label of every question, with a short own-words description. Question text is not stored. The topics were read
from the scanned past papers by a model, so some low/medium-confidence items (marked in the data) may be wrong,
especially for Sinhala-only years and phone-photo scans.

Run from this folder: `python backtest.py` (accuracy check), `python predict.py` (writes `predictions.json`; copy it to
`../app/data/`), `python trend.py` (score table). `selected_topics.json` lists the topics practice questions were written for.
