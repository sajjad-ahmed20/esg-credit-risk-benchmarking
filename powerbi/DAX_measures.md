# Power BI model and DAX

## Load
Get Data > Text/CSV for every file in `powerbi/data/`. Set `Company_ID` as text everywhere. Regenerate the files with `python3 tools/build_powerbi_tables.py` after any engine re-run.

## Relationships (all single direction, one to many from the dimension)
| From (one) | To (many) |
|---|---|
| dim_company[Company_ID] | fact_composite_inputs, fact_composite_default, fact_scenarios, fact_esg_summary, fact_esg_pillars, fact_esg_indicators, fact_fin_summary, fact_fin_ratios, fact_climate_summary, fact_climate_factors |

`dim_scenario` stays unrelated; it feeds a slicer only.

## Parameters (Modeling > New parameter > Numeric range)
- `W Fin`: 0 to 100, step 5, default 45
- `W ESG`: 0 to 100, step 5, default 30

Climate takes the remainder, so the three always sum to 100.

## Measures
```DAX
W Climate = 100 - [W Fin Value] - [W ESG Value]

Weights Valid = IF([W Climate] >= 0, 1, 0)

Selected Perimeter = SELECTEDVALUE(fact_composite_inputs[Perimeter], "Primary")

Composite Score =
IF([Weights Valid] = 0, BLANK(),
   VAR p  = [Selected Perimeter]
   VAR wf = [W Fin Value] / 100
   VAR we = [W ESG Value] / 100
   VAR wc = [W Climate] / 100
   RETURN CALCULATE(
       SUMX(fact_composite_inputs,
            wf * fact_composite_inputs[Financial] + we * fact_composite_inputs[Core_ESG] + wc * fact_composite_inputs[Climate]),
       fact_composite_inputs[Perimeter] = p))

Composite Rank =
IF(ISBLANK([Composite Score]), BLANK(),
   RANKX(ALLSELECTED(dim_company[Company_ID]), [Composite Score], , DESC, Skip))

Composite Primary =
VAR wf = [W Fin Value] / 100 VAR we = [W ESG Value] / 100 VAR wc = [W Climate] / 100
RETURN CALCULATE(
   SUMX(fact_composite_inputs, wf * fact_composite_inputs[Financial] + we * fact_composite_inputs[Core_ESG] + wc * fact_composite_inputs[Climate]),
   fact_composite_inputs[Perimeter] = "Primary")

Composite Alternative =
VAR wf = [W Fin Value] / 100 VAR we = [W ESG Value] / 100 VAR wc = [W Climate] / 100
RETURN CALCULATE(
   SUMX(fact_composite_inputs, wf * fact_composite_inputs[Financial] + we * fact_composite_inputs[Core_ESG] + wc * fact_composite_inputs[Climate]),
   fact_composite_inputs[Perimeter] = "Alternative")

Perimeter Gap = ABS([Composite Primary] - [Composite Alternative])

Perimeter Note = IF([Perimeter Gap] >= 5, "Perimeter-sensitive: " & FORMAT([Composite Alternative], "0.0") & " on " & MAX(dim_company[Alternative_Perimeter]), "")
```
`Perimeter Gap >= 5` flags ONGC (about 20), Tata Steel (about 16) and Tata Motors (about 3.6, not flagged). Keep the 5-point threshold visible in the page notes.

## Checks before you trust the report
1. Set sliders to 45 / 30 and Perimeter = Primary: `Composite Score` must equal `fact_composite_default[Composite]` for all nine companies (for example ITC 79.1, Tata Steel 40.1).
2. Perimeter = Alternative: values must equal `Composite_alt` (ONGC 57.3, Tata Steel 55.9).
3. Drag `W Fin` to 100 and `W ESG` to 0: the order must equal the financial ranking (ITC and ONGC tied at the top).
4. Drag `W Fin` + `W ESG` above 100: the visuals must go blank, not show negative climate weights.
