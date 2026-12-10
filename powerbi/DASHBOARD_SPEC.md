# Dashboard spec (Power BI Desktop)

Audience: a credit analyst comparing nine NIFTY 50 companies. Every score is 0-100, higher is stronger (lower risk). Model and measures are in `DAX_measures.md`.

Global slicers (synced across pages): **Perimeter** (`fact_composite_inputs[Perimeter]`, single select, default Primary), **Sector** (`dim_company[Sector]`). Weight sliders `W Fin` and `W ESG` on page 1 and page 4 only.

## Page 1 - Ranking
- Left: `W Fin` and `W ESG` sliders, with a card showing `W Climate` and a warning text box when `Weights Valid = 0`.
- Centre: horizontal bar chart, axis `dim_company[Short_Name]` sorted by `Composite Score`, tooltip with Financial, Core ESG, Climate, `Composite Rank`.
- Right: table with Short_Name, `Composite Score`, `Composite Rank`, `Perimeter Note`, `dim_company[Sector_Risk_Flag]`. Conditional-format the flag text (High red, Elevated or Watch amber).
- Footer text: "Weights are a design choice (default 45/30/25). Sector_Risk_Flag is shown beside the score and does not change it."

## Page 2 - Compare
- Pick up to three companies (multi-select slicer on `Short_Name`).
- Radar or clustered column: Financial, Core ESG, Climate, Transition, Physical (from `fact_composite_inputs` and `fact_climate_summary`).
- Table of the five financial ratios (`fact_fin_ratios`, Value and Score) and the three Core ESG principles (`fact_esg_pillars`, Level = Core).

## Page 3 - Company drill-down
Selected company from a slicer or a drill-through from page 1.
- Cards: Composite (both perimeters), Financial, Core ESG, Climate, Full ESG, Leadership score.
- Financial: ratio value vs score table (`fact_fin_ratios`) with a note that Tata Steel's reported ratios use the company's own definitions.
- ESG: indicator table from `fact_esg_indicators` (Indicator_ID, Description, Disclosed, Indicator_Total, Source_Page, Notes), sorted lowest total first to surface gaps.
- Climate: `fact_climate_factors` table (Factor, Sector_Rating, Company_Adjustment, Rating, Evidence_Type, Rationale). Colour Evidence_Type so "Analyst judgement" rows are visibly different from fetched-source rows.

## Page 4 - Scenarios and robustness
- Matrix: rows Short_Name, columns `fact_scenarios[Scenario]`, values Rank, Perimeter slicer applied. Heat colouring on rank.
- Range chart (error bars or min-max): `fact_composite_default[MC_score_p5]`, `MC_score_p50`, `MC_score_p95` per company, with a text note "5,000 random weight draws, both perimeters pooled".
- Card pair: `P_top3` and `P_bottom3` per selected company.
- Live what-if: the page 1 sliders feed a small ranked table so the viewer can compare their weights with the scenario matrix.

## Page 5 - Method and limits
Text only: the three score definitions (one line each), the perimeter rule, the sample size (9), and these limits:
1. Climate is sector-level: HUL, Nestle India and Britannia tie at 60.0.
2. Most climate ratings are analyst judgement; the evidence type is shown per row.
3. ITC and ONGC hit the 100 ceiling on financial health.
4. Core ESG spans only about 70-77, so it separates companies little.
5. Composite weights are a design choice, not estimated.

## Style
One accent colour for scores, amber for flags and perimeter ranges, grey for everything else. Number format 0.0 for scores, integer ranks. Page size 16:9. Alt text on every visual.
