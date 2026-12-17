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
   RANKX(ALL(dim_company), [Composite Score], , DESC, Skip))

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

---

## Helper measures used by the finished report (added in the build)

Pattern note: a measure inside a `CALCULATE` filter is evaluated in the outer context and fails
with a PLACEHOLDER error, so the perimeter is first stored in a `VAR p`.

```dax
Financial Score  = VAR p = [Selected Perimeter] RETURN CALCULATE(SUM(fact_composite_inputs[Financial]), fact_composite_inputs[Perimeter] = p)
Core ESG Score   = VAR p = [Selected Perimeter] RETURN CALCULATE(SUM(fact_composite_inputs[Core_ESG]), fact_composite_inputs[Perimeter] = p)
Climate Score    = VAR p = [Selected Perimeter] RETURN CALCULATE(SUM(fact_composite_inputs[Climate]), fact_composite_inputs[Perimeter] = p)

Scenario Rank =
    VAR p = SELECTEDVALUE(fact_scenarios[Perimeter], "Primary")
    RETURN IF(ISINSCOPE(dim_company[Short_Name]) && ISINSCOPE(fact_scenarios[Scenario]),
              CALCULATE(SUM(fact_scenarios[Rank]), fact_scenarios[Perimeter] = p))

Ratio Score  = IF(ISINSCOPE(dim_company[Short_Name]) && ISINSCOPE(fact_fin_ratios[Metric]), SUM(fact_fin_ratios[Score]))
Pillar Core  = IF(ISINSCOPE(dim_company[Short_Name]) && ISINSCOPE(fact_esg_pillars[Principle]), CALCULATE(SUM(fact_esg_pillars[Score]), fact_esg_pillars[Level] = "Core"))
Pillar Full  = IF(ISINSCOPE(dim_company[Short_Name]) && ISINSCOPE(fact_esg_pillars[Principle]), CALCULATE(SUM(fact_esg_pillars[Score]), fact_esg_pillars[Level] = "Full"))
```
The `ISINSCOPE` guards return blank at total level, so rank and score matrices show no meaningless totals.
Verified in Power BI Desktop: default and Alternative perimeter match the Python composite for all nine companies.
