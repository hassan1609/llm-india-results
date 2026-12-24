# Lakhs, Crores and Consolidated: Can Frontier LLMs Read Indian Quarterly Results?

**Question.** Indian listed companies publish quarterly results as PDFs, usually in lakhs or crores, with standalone and consolidated statements and five period columns side by side. When today's frontier models (Claude, GPT-6.x via Codex, Gemini) read these PDFs, how often do they report the right figure? When they're wrong, *how* are they wrong: unit scale, wrong column, standalone vs. consolidated, or sign? And how much of a "correct" answer is memory rather than reading?

**Status:** pipeline complete and tested on fixtures. Real filings to come.

## Why this, why now

Financial-statement extraction is well studied for **US 10-K filings**: FinQA/TAT-QA, FinTagging (arXiv 2505.20650), FinVerBench (arXiv 2605.29586) and a NeurIPS 2026 paper that validates LLM extraction from 10-Ks against inline XBRL. Indian filings differ in ways that matter for errors: the lakh/crore number system, a standard table with five period columns (this quarter, previous quarter, year-ago quarter, and both year-to-dates), and paired standalone and consolidated statements. They also come with an exact answer key: BSE has required results to be filed in XBRL within 24 hours of the PDF since April 2017, and NSE offers the XBRL for download. To our knowledge, no study grades current models on Indian results against that XBRL; check before submitting.

## Design

| Part | What |
| --- | --- |
| Filings | ~40 NIFTY and mid/small-cap companies × 2 recent quarters × {standalone, consolidated} ≈ 160 extractions; include quarters after the models' training cutoffs |
| Ground truth | the same filing's XBRL (`finres/xbrl.py`, generic parser; element names mapped in `config.yaml`) |
| Fields | revenue from operations, total income, profit before tax, net profit, basic EPS, diluted EPS (current-quarter column) |
| Scoring (`finres/score.py`) | correct (±0.5%), scale error (10², 10³, 10⁵, 10⁶, 10⁷), wrong period, wrong nature (standalone ↔ consolidated), sign error, missing, other |
| Ablation | **open-book** (PDF text) vs. **closed-book** (no document): the closed-book run measures memorisation, split by filing date vs. training cutoff |
| Models | `claude_cli`, `codex_cli`, `antigravity_cli` (or `gemini_cli`) (subscriptions) or any API provider in `eval/llm.py` |

## Data collection (manual, ~1 day)

1. For each company and quarter, download from NSE (Corporate filings → Financial Results) or BSE: the **results PDF** and the **XBRL** files (standalone and consolidated).
2. Save them under `data/raw/` and list them in `data/pairs.csv`: `company,symbol,quarter_end,nature,results_pdf,xbrl` (one row per nature).
3. Check the field mapping on the first file: `python -m scripts.inspect_xbrl data/raw/<file>.xml`, then adjust `fields:` in `config.yaml` if element names differ.
4. Scanned (image-only) PDFs give no text; OCR them first (`ocrmypdf in.pdf out.pdf`) or drop them, and record which.

Raw filings stay out of the repo (`.gitignore`); `pairs.csv` documents exactly which filings were used.

## Running

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m scripts.run_eval --provider mock --models claude --pairs tests/fixtures/pairs.csv   # offline smoke test
python -m scripts.run_eval --models claude --limit 3                                         # pilot
python -m scripts.run_eval                                                                   # all (resumable)
python -m analysis.report                                                                    # results/report.md
```

## Plan (3 weeks)

- **Week 1:** collect ~160 PDF/XBRL pairs; check the mapping; pilot 5 filings; freeze prompts.
- **Week 2:** open-book and closed-book runs for 3 models.
- **Week 3:** error anatomy (scale vs. column vs. nature), memorisation split by date, 4–6 annotated failures, paper.

## Limitations

Only six headline fields; XBRL itself can contain tagging errors (spot-check disagreements by hand against the PDF and report any XBRL errors found, which is a finding in itself); companies' table layouts vary; CLI runs describe models as shipped in their agents.

## Paper outline

1. Introduction: why Indian results are a different reading task. 2. Related work (10-K extraction and XBRL benchmarks). 3. Data: filings and XBRL ground truth. 4. Protocol and error taxonomy. 5. Results: accuracy, error anatomy, standalone vs. consolidated. 6. Memorisation: closed-book vs. open-book by date. 7. Limitations. 8. Conclusion.
