# Runbook: load one company's audited financials (one company per run)

Project: NIFTY50 ESG Credit Risk Dashboard - Financial Health engine.
Read `data/inputs/fin_queue.json`, take the first company with status "todo", do the steps below, then STOP after that one company.

## Steps
1. Find the company's audited FY2025 results (year ended 31 Mar 2025): the board-outcome / results PDF on the company's own site or NSE. It contains the Statement of Assets and Liabilities (current assets and current liabilities) and, for companies with listed debt, the SEBI ratio table (D/E, current ratio, interest service coverage). Use web_search first; web_fetch only accepts URLs that appeared in a search result. BSE blocks fetches - use the company site, NSE, or a Business Standard mirror.
2. Decide the perimeter. Score on the perimeter the company's BRSR uses (Section A Q13 "Reporting boundary"; if not visible, use the BRSR assurance statement). Record how you decided. Capture BOTH perimeters (standalone and consolidated); the other one becomes the sensitivity.
3. Extract, in Rs crore:
   - sales = revenue from operations
   - op_profit = revenue - (materials + purchases + inventory change + employee + other expenses + product development, net of amounts capitalised). EXCLUDE other income, FX gains/losses and exceptional items.
   - other_income, interest (finance costs), depreciation, pbt
   - net_profit from CONTINUING operations (exclude gains on discontinued operations)
   - exceptional_posttax = post-tax one-off GAINS left inside continuing profit (0 if none)
   - equity_capital, reserves (other equity; owners' share), borrowings (non-current + current borrowings, excluding lease liabilities)
   - current_assets, current_liabilities, total_assets, total_assets_prev
4. Add the entry to `data/inputs/fin_primary_filings.json`, copying the structure of an existing entry (NTPC is the cleanest example): name, display_name, basis_for_scoring, source, brsr_boundary, notes, standalone{...}, consolidated{...}.
5. QA GATE: compute debt/equity = borrowings / (equity_capital + reserves) and current ratio = current_assets / current_liabilities. If the filing reports its own ratios, they must agree within 0.03. If not, re-check the extraction before going further and do not publish.
6. Run the pipeline in a working folder containing models/Financial_Health_Model.xlsx, notebooks/Financial_Engine_Step2.ipynb, data/inputs/fin_primary_filings.json and data/outputs/esg_company_scores.csv:
   - `python3 tools/apply_primary_filings.py`
   - recalculate the workbook (xlsx skill: scripts/recalc.py)
   - execute the notebook's code cells; the cell printing "Max difference vs workbook formulas" must show < 0.05
7. Save outputs (workbook, notebook, data/outputs/fin_metrics.csv, data/outputs/fin_scores.csv, data/outputs/esg_fin_interim.csv, data/outputs/fin_sensitivity.csv, charts, filings JSON). Set the company's status to "done" in data/inputs/fin_queue.json and append an entry to docs/fin_run_log.md: date, company, perimeter and why, key ratios, source URL, QA result, score before and after.

## Known pitfalls
- Files in a working sandbox may not persist between sessions: save everything to the outputs folder.
- Long PDFs can be truncated on fetch; the results filing is usually short enough, but if it is cut off, look for a shorter results-only document.
- The Screener current-ratio "proxy" (Other Assets / Other Liabilities) is unreliable: it overstated NTPC (1.47 vs 0.96) and POWERGRID (1.35 vs 0.73).
- Do not auto-publish a result that fails the QA gate; log it as "needs review" instead.
