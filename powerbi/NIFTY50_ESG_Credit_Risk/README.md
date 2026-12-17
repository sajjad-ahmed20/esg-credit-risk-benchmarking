# Power BI project (PBIP)

Open `NIFTY50_ESG_Credit_Risk.pbip` in Power BI Desktop (developer mode / PBIP preview features on).
Then set the `DataFolder` parameter (Transform data > Edit parameters) to the full path of `powerbi/data` in this repo, and Refresh.

Pages: 1 Ranking (weight and perimeter slicers), 2 Compare, 3 Company drill-down, 4 Scenarios and robustness, 5 Method and limits.
Generated page files come from `tools/build_report_pages.py`; Power BI rewrites them on save.
