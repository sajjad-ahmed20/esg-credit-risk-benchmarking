# ESG-Linked Credit Risk Benchmarking (NIFTY 50, Indian large caps)

Scores listed companies the way a lender would: **ESG disclosure quality** (SEBI BRSR, FY2024-25), **financial health** (sector-relative), and **climate risk** (TCFD, sector level), then combines them into a composite credit-ESG score (composite in progress).

> Status: independent research, ongoing. All 9 companies are scored on the same 39-indicator ESG template; financials for all 9 are loaded from audited results filings.

## Companies
NTPC, POWERGRID, ONGC, ITC, HUL, Nestle India, Britannia, Tata Steel, Tata Motors.

## Method
| Dimension | How it is scored |
|---|---|
| ESG | BRSR rubric over 39 indicators (Principles 1, 6, 8): Completeness 40 + Quality 35 + Verification 25. Essential-tier "Core ESG" feeds the composite; Leadership depth is reported separately. |
| Financial health | D/E, interest cover, EBITDA margin, ROA, current ratio, scored against sector-specific Good/Poor bands: `100 x (value - Poor)/(Good - Poor)`, clipped 0-100. Standalone vs consolidated perimeter is matched to each company's BRSR boundary. |
| Climate risk | TCFD-style, sector level first. Transition 60% (carbon intensity 35 / policy and carbon pricing 35 / technology and market 30) + Physical 40% (acute 50 / chronic 50). Each factor is rated 1-5 per sector group with evidence and source in `climate_sector_matrix.csv`; company adjustments (default 0) are in `climate_company_map.csv`. Score = 100 x (5 - weighted rating)/4, higher = lower risk. |
| Composite | Planned: 45% Financial / 30% ESG / 25% Climate, weights adjustable, with a sector-risk flag overlay. |

Robustness: scenario tests and a 5,000-draw Dirichlet Monte Carlo over weights.

## Early finding
ESG disclosure quality varies little across the companies (Core ESG 69.9-76.9) while financial health varies widely (28-100); the two are only weakly related (Spearman -0.21, n=9, not significant). Disclosure scores alone do not separate credit strength.

## Climate result
NTPC (14.7) and Tata Steel (24.5) are the highest climate risk and stay in the bottom two across every weight scenario and 5,000 random weight draws (rank 8-9). POWERGRID scores best (65.2), then the three FMCG names at 60.0 each. Tata Motors, ONGC and ITC sit in between and their order moves with the weights. Ratings are mostly analyst judgement (the evidence type is flagged per row); only the power-sector physical risk, the CBAM and the CCTS coverage points are tied to fetched sources.

## Repo layout
```
notebooks/   ESG_Engine_Step1, Financial_Engine_Step2, Climate_Engine_Step3 (run in this order)
models/      BRSR_Extraction_Template.xlsx, Financial_Health_Model.xlsx, Climate_Risk_Model.xlsx (live formulas)
data/inputs/ fin_primary_filings.json (audited-filing figures), fin_raw_screener.json (reference only),
             climate_sector_matrix.csv (ratings + evidence), climate_company_map.csv (adjustments), fin_queue.json
data/outputs/ esg_*.csv, fin_*.csv, climate_*.csv (generated results)
figures/     charts
tools/       apply_primary_filings.py (repeatable filing load)
docs/        RUNBOOK_financial_filings.md, fin_run_log.md
```

## Run
All paths are relative to the repo root, so run everything from there (in Colab: clone the repo, then `%cd` into it).
```
pip install pandas openpyxl matplotlib scipy jupyter
python3 tools/apply_primary_filings.py     # only after changing data/inputs/fin_primary_filings.json
jupyter nbconvert --to notebook --execute --inplace notebooks/ESG_Engine_Step1.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/Financial_Engine_Step2.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/Climate_Engine_Step3.ipynb
```
If the filings script rewrites `models/Financial_Health_Model.xlsx`, recalculate it (open and save in Excel or LibreOffice) before running the financial notebook, which checks Python against the workbook's cached values.

## Limitations
- Small sample (9 companies), so sector bands are fixed Good/Poor ranges, not peer quartiles.
- Tata Motors' BRSR covers standalone TML, Commercial Vehicle business only (JLR excluded). The financial model uses standalone figures as originally reported for FY25; BRSR turnover (Rs 68,023 crore) is within about 2% of model sales (Rs 69,419 crore), but the model's source also includes the Tata Cummins joint operation that the BRSR excludes, so the perimeters are close, not identical.
- Perimeter matters. Each company is scored on the perimeter its BRSR uses, and the other is kept as a sensitivity: ONGC moves from 100 (standalone) to 55.9 (consolidated) and Tata Steel from 28.2 (consolidated) to 63.4 (standalone). Rankings of those two should be read with that range.
- Company-reported SEBI ratios use their own definitions (for example Tata Steel's net-debt/average-equity D/E), so they are used as a cross-check on that basis, not compared directly to the model's gross-debt ratios.
- Nestle India's prior-year total assets (used only in average assets for ROA) is a Screener consolidated figure, and its exceptional gain is not described in the filing summary.
- Climate scores are sector-level: HUL, Nestle India and Britannia tie at 60.0 because nothing yet separates them, and ITC differs only through two documented adjustments. Company-level measured intensity (Scope 1+2 per rupee of revenue from the BRSR) is the planned refinement.
- Climate ratings for power transmission acute risk and most technology-shift factors are judgement; the Oxford power-sector study covers generation only. Tata Steel's EU/UK carbon-price exposure (Netherlands, UK) is noted but not sourced from a fetched page. The WRI water-stress figures are from 2018.
- BRSR PDFs are not included; they are public on company and exchange sites.
