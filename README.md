# ESG-Linked Credit Risk Benchmarking (NIFTY 50, Indian large caps)

Scores listed companies the way a lender would: **ESG disclosure quality** (SEBI BRSR, FY2024-25), **financial health** (sector-relative), and, in progress, **climate risk** (TCFD), then combines them into a composite credit-ESG score.

> Status: independent research, ongoing. All 9 companies are scored on the same 39-indicator ESG template; financials for all 9 are loaded from audited results filings.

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
ESG disclosure quality varies little across the companies (Core ESG 69.9-76.9) while financial health varies widely (28-100); the two are only weakly related (Spearman -0.21, n=9, not significant). Disclosure scores alone do not separate credit strength.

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
- Tata Motors' BRSR covers standalone TML, Commercial Vehicle business only (JLR excluded). The financial model uses standalone figures as originally reported for FY25; BRSR turnover (Rs 68,023 crore) is within about 2% of model sales (Rs 69,419 crore), but the model's source also includes the Tata Cummins joint operation that the BRSR excludes, so the perimeters are close, not identical.
- Perimeter matters. Each company is scored on the perimeter its BRSR uses, and the other is kept as a sensitivity: ONGC moves from 100 (standalone) to 55.9 (consolidated) and Tata Steel from 28.2 (consolidated) to 63.4 (standalone). Rankings of those two should be read with that range.
- Company-reported SEBI ratios use their own definitions (for example Tata Steel's net-debt/average-equity D/E), so they are used as a cross-check on that basis, not compared directly to the model's gross-debt ratios.
- Nestle India's prior-year total assets (used only in average assets for ROA) is a Screener consolidated figure, and its exceptional gain is not described in the filing summary.
- BRSR PDFs are not included; they are public on company and exchange sites.
