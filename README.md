# ESG-Linked Credit Risk Benchmarking (NIFTY 50, Indian large caps)

Scores listed companies the way a lender would: **ESG disclosure quality** (SEBI BRSR, FY2024-25), **financial health** (sector-relative), and, in progress, **climate risk** (TCFD), then combines them into a composite credit-ESG score.

> Status: independent research, ongoing. 9 companies scored on ESG; financials loaded from audited results for 6 so far.

## Companies
NTPC, POWERGRID, ONGC, ITC, HUL, Nestle India, Britannia, Tata Steel, Tata Motors.

## Method
| Dimension | How it is scored |
|---|---|
| ESG | BRSR rubric over 39 indicators (Principles 1, 6, 8): Completeness 40 + Quality 35 + Verification 25. Essential-tier "Core ESG" feeds the composite; Leadership depth is reported separately. |
| Financial health | D/E, interest cover, EBITDA margin, ROA, current ratio, scored against sector-specific Good/Poor bands: `100 x (value - Poor)/(Good - Poor)`, clipped 0-100. Standalone vs consolidated perimeter is matched to each company's BRSR boundary. |
| Climate risk | Planned: TCFD physical + transition risk, sector level first. |
| Composite | Planned: 45% Financial / 30% ESG / 25% Climate, weights adjustable, with a sector-risk flag overlay. |

Robustness: scenario tests and a 5,000-draw Dirichlet Monte Carlo over weights.

## Early finding
ESG disclosure quality varies little across the companies (Core ESG about 70-77) while financial health varies widely (29-100); the two are only weakly related (Spearman -0.16, n=8). Disclosure scores alone do not separate credit strength.

## Repo layout
- `BRSR_Extraction_Template.xlsx` - indicator-level extraction and live scoring formulas
- `ESG_Engine_Step1.ipynb` - validates, scores and exports ESG results (Colab)
- `Financial_Health_Model.xlsx`, `Financial_Engine_Step2.ipynb` - financial scoring and robustness
- `fin_primary_filings.json` - figures taken from audited results filings
- `fin_raw_screener.json` - original Screener.in data (reference only)
- `tools/apply_primary_filings.py`, `tools/RUNBOOK_financial_filings.md` - repeatable filing-load process
- `fin_queue.json`, `fin_run_log.md` - what is loaded and what is next
- `esg_*.csv`, `fin_*.csv` - outputs; `figures/` - charts

## Run
Run from the repo root (scripts read files from the working folder).
```
pip install pandas openpyxl matplotlib
python3 tools/apply_primary_filings.py
```
Notebooks open in Google Colab; upload the workbooks when prompted.

## Limitations
- Small sample (9 companies), so sector bands are fixed Good/Poor ranges, not peer quartiles.
- Tata Motors' ESG score came from an earlier methodology and is being re-scored on the 39-indicator template; do not rank it against the others yet.
- Some current-ratio values are proxies from Screener data until the filing figures are loaded.
- BRSR PDFs are not included; they are public on company and exchange sites.
