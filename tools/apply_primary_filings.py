"""Apply data/inputs/fin_primary_filings.json to models/Financial_Health_Model.xlsx and patch notebooks/Financial_Engine_Step2.ipynb.

Run from a working directory that contains models/Financial_Health_Model.xlsx, notebooks/Financial_Engine_Step2.ipynb and
data/inputs/fin_primary_filings.json. Idempotent: running it again just re-applies the data.
"""
import json
import re
from copy import copy

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

FONT = "Arial"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
BLUE = Font(name=FONT, size=10, color="0000FF")
BLACK = Font(name=FONT, size=10, color="000000")

data = json.load(open("data/inputs/fin_primary_filings.json"))
wb = openpyxl.load_workbook("models/Financial_Health_Model.xlsx")
wi, wbn, wc, wn = wb["Inputs"], wb["Bands"], wb["Calc"], wb["Notes"]
alt = wb["Alt_Perimeter"]

# ------------------------------------------------------------------ Inputs: new columns
NEW = {22: ("Current_Assets", 16), 23: ("Current_Liabilities", 18), 24: ("Data_Source", 34)}
for c, (name, width) in NEW.items():
    for ws in (wi, alt):
        if ws.cell(row=1, column=c).value != name:
            cell = ws.cell(row=1, column=c, value=name)
            src = ws.cell(row=1, column=21)
            cell.font, cell.fill, cell.alignment, cell.border = copy(src.font), copy(src.fill), copy(src.alignment), copy(src.border)
            ws.column_dimensions[get_column_letter(c)].width = width

H = {wi.cell(row=1, column=c).value: c for c in range(1, 25)}
ORDER = [wi.cell(row=r, column=1).value for r in range(2, 11)]

# default data-source label for rows that have none yet
for r in range(2, 11):
    if wi.cell(row=r, column=H["Data_Source"]).value is None:
        basis = "standalone" if "standalone" in str(wi.cell(row=r, column=H["Period"]).value).lower() else "consolidated"
        c = wi.cell(row=r, column=H["Data_Source"], value=f"Screener ({basis})")
        c.font, c.border = BLACK, BORDER


def row_values(rec, basis):
    d = rec[basis]
    name = rec.get("display_name", rec["name"]) if basis == rec["basis_for_scoring"] else f"{rec['name']} ({basis})"
    if basis == "standalone" and "(" not in name:
        name = f"{rec['name']} (standalone)"
    return {
        "Company_Name": name, "Period": f"Mar 2025 ({basis})",
        "Sales": d["sales"], "Op_Profit": d["op_profit"], "Other_Income": d["other_income"], "Interest": d["interest"],
        "Depreciation": d["depreciation"], "PBT": d["pbt"], "Net_Profit": d["net_profit"],
        "Exceptional_PostTax": d.get("exceptional_posttax", 0), "Equity_Capital": d["equity_capital"],
        "Reserves": d["reserves"], "Borrowings": d["borrowings"], "Other_Liabilities": None, "Other_Assets": None,
        "Total_Assets": d["total_assets"], "Total_Assets_Prev": d["total_assets_prev"],
        "Current_Assets": d["current_assets"], "Current_Liabilities": d["current_liabilities"],
        "Source_URL": rec["source"], "Data_Source": f"Results filing ({basis})",
        "Notes": " ".join(x for x in [rec.get("notes", ""), f"BRSR boundary: {rec['brsr_boundary']}." if rec.get("brsr_boundary") else ""] if x),
    }


def write_row(ws, r, vals):
    for k, v in vals.items():
        c = ws.cell(row=r, column=H[k], value=v)
        c.border = BORDER
        c.font = BLUE if k in {"Sales", "Op_Profit", "Other_Income", "Interest", "Depreciation", "PBT", "Net_Profit",
                               "Exceptional_PostTax", "Equity_Capital", "Reserves", "Borrowings", "Total_Assets",
                               "Total_Assets_Prev", "Current_Assets", "Current_Liabilities"} else BLACK
        if k in {"Sales", "Op_Profit", "Other_Income", "Interest", "Depreciation", "PBT", "Net_Profit", "Exceptional_PostTax",
                 "Equity_Capital", "Reserves", "Borrowings", "Total_Assets", "Total_Assets_Prev", "Current_Assets",
                 "Current_Liabilities"}:
            c.number_format = "#,##0"
        if k == "Notes":
            c.alignment = Alignment(wrap_text=True, vertical="top")


# collect existing Alt_Perimeter data rows (drop the free-text note row)
alt_rows = {}
for r in range(2, 25):
    cid = alt.cell(row=r, column=1).value
    if cid in ORDER:
        alt_rows[cid] = {alt.cell(row=1, column=c).value: alt.cell(row=r, column=c).value for c in range(1, 25)}
        alt_rows[cid]["Company_ID"] = cid
for r in range(2, 25):
    for c in range(1, 25):
        alt.cell(row=r, column=c).value = None

applied = []
for cid, rec in data.items():
    r = ORDER.index(cid) + 2
    basis = rec["basis_for_scoring"]
    vals = row_values(rec, basis)
    vals["Sector"] = None
    vals.pop("Sector")
    write_row(wi, r, vals)
    other = "consolidated" if basis == "standalone" else "standalone"
    if rec.get(other):
        av = row_values(rec, other)
        av["Company_ID"] = cid
        av["Sector"] = wi.cell(row=r, column=3).value
        alt_rows[cid] = av
    applied.append(f"{cid}({basis})")

for i, (cid, vals) in enumerate(alt_rows.items(), start=2):
    for k, v in vals.items():
        if k in H:
            c = alt.cell(row=i, column=H[k], value=v)
            c.font = BLUE if isinstance(v, (int, float)) else BLACK
            c.border = BORDER
            if isinstance(v, (int, float)):
                c.number_format = "#,##0"
    for k in ("Company_ID", "Sector"):
        pass
    alt.cell(row=i, column=3, value=vals.get("Sector") or alt.cell(row=i, column=3).value)
note_row = len(alt_rows) + 4
alt.cell(row=note_row, column=1,
         value="Sensitivity only: the other perimeter for companies scored on standalone/consolidated. The base case uses the perimeter that matches each company's BRSR.").font = Font(name=FONT, size=9, italic=True)

# ------------------------------------------------------------------ Bands + Calc
if wbn.cell(row=6, column=1).value != "Current Ratio":
    wbn.cell(row=6, column=1, value="Current Ratio")
wbn.cell(row=6, column=10,
         value="Current assets / current liabilities from the company's audited results filing where loaded (Calc column P shows 'Filing'); otherwise a PROXY (Screener Other Assets / Other Liabilities), which is not a true current ratio and overstated NTPC's liquidity by ~50%. FMCG runs negative working capital, so its floor is lower.")
wc.cell(row=1, column=8, value="Current Ratio")
if wc.cell(row=1, column=16).value != "Current ratio basis":
    cell = wc.cell(row=1, column=16, value="Current ratio basis")
    src = wc.cell(row=1, column=15)
    cell.font, cell.fill, cell.alignment, cell.border = copy(src.font), copy(src.fill), copy(src.alignment), copy(src.border)
    wc.column_dimensions["P"].width = 16
for r in range(2, 11):
    wc.cell(row=r, column=8,
            value=f"=IF(AND(ISNUMBER(Inputs!V{r}),ISNUMBER(Inputs!W{r})),Inputs!V{r}/Inputs!W{r},Inputs!Q{r}/Inputs!P{r})")
    c = wc.cell(row=r, column=16, value=f'=IF(AND(ISNUMBER(Inputs!V{r}),ISNUMBER(Inputs!W{r})),"Filing","Proxy")')
    c.font, c.border, c.alignment = BLACK, BORDER, Alignment(horizontal="center")
wc.cell(row=12, column=1,
        value="Interest coverage for ITC (~537x) is real - the company is almost debt-free - and simply scores the 100 cap. Current ratio uses the audited filing where loaded (column P), otherwise a proxy.")

# ------------------------------------------------------------------ Notes sheet
for r in range(1, wn.max_row + 1):
    v = wn.cell(row=r, column=1).value
    if isinstance(v, str) and v.startswith("4. Current ratio"):
        wn.cell(row=r, column=1, value="4. Current ratio. Where a company's audited results filing is loaded, current assets / current liabilities come straight from it (Calc column P = 'Filing'). The rest still use a Screener proxy (Other Assets / Other Liabilities). The proxy is unreliable: it showed NTPC at 1.47 when its filing reports 0.96.")
perims = [x for x in applied]
txt = "9. Perimeter and source. Companies scored from their own audited results filings: " + ", ".join(perims) + ". Each is scored on the perimeter its BRSR uses; the other perimeter is kept on Alt_Perimeter and tested as a sensitivity."
found = False
for r in range(1, wn.max_row + 1):
    v = wn.cell(row=r, column=1).value
    if isinstance(v, str) and v.startswith("9. Perimeter and source"):
        wn.cell(row=r, column=1, value=txt)
        found = True
if not found:
    r = wn.max_row + 1
    c = wn.cell(row=r, column=1, value=txt)
    c.font, c.alignment = Font(name=FONT, size=10), Alignment(wrap_text=True, vertical="top")
    wn.row_dimensions[r].height = 44

wb.save("models/Financial_Health_Model.xlsx")
print("workbook updated:", applied)

# ------------------------------------------------------------------ notebook patch (one-off, idempotent)
nb = json.load(open("notebooks/Financial_Engine_Step2.ipynb"))
changed = 0
for cell in nb["cells"]:
    s = "".join(cell["source"])
    o = s
    if '"Other_Liabilities", "Other_Assets", "Total_Assets"' in s:
        s = s.replace('"Borrowings", "Other_Liabilities", "Other_Assets", "Total_Assets", "Total_Assets_Prev"]',
                      '"Borrowings", "Total_Assets", "Total_Assets_Prev"]')
        s = s.replace('assert inputs[required].notna().all().all(), "missing input values"',
                      'assert inputs[required].notna().all().all(), "missing input values"\n'
                      'has_actual = inputs.Current_Assets.notna() & inputs.Current_Liabilities.notna()\n'
                      'has_proxy = inputs.Other_Assets.notna() & inputs.Other_Liabilities.notna()\n'
                      'assert (has_actual | has_proxy).all(), "every company needs actual or proxy current-ratio inputs"')
    if "Current_Ratio_Proxy" in s or "Current Ratio (proxy)" in s:
        s = s.replace('"Borrowings", "Other_Liabilities", "Other_Assets", "Total_Assets", "Total_Assets_Prev"]',
                      '"Borrowings", "Total_Assets", "Total_Assets_Prev"]')
        s = s.replace('assert inputs[required].notna().all().all(), "missing input values"',
                      'assert inputs[required].notna().all().all(), "missing input values"\n'
                      'has_actual = inputs.Current_Assets.notna() & inputs.Current_Liabilities.notna()\n'
                      'has_proxy = inputs.Other_Assets.notna() & inputs.Other_Liabilities.notna()\n'
                      'assert (has_actual | has_proxy).all(), "every company needs actual or proxy current-ratio inputs"')
        s = s.replace('m["Current_Ratio_Proxy"] = inputs.Other_Assets / inputs.Other_Liabilities',
                      'm["Current_Ratio"] = np.where(has_actual, inputs.Current_Assets / inputs.Current_Liabilities,\n'
                      '                             inputs.Other_Assets / inputs.Other_Liabilities)\n'
                      'm["Current_Ratio_Basis"] = np.where(has_actual, "Filing", "Proxy")')
        s = s.replace("- Current Ratio (proxy) = other assets / other liabilities",
                      "- Current Ratio = current assets / current liabilities from the company's audited results filing where loaded, otherwise a proxy (Screener Other Assets / Other Liabilities) - see the *Current_Ratio_Basis* column")
        s = s.replace("the Current Ratio is a *proxy* (Screener's Other Assets / Other Liabilities)",
                      "the Current Ratio is a *proxy* for any company whose audited filing is not yet loaded (Other Assets / Other Liabilities)")
        s = s.replace("Current Ratio (proxy)", "Current Ratio").replace("Current_Ratio_Proxy", "Current_Ratio")
    if 'if "Alt_Perimeter" in pd.ExcelFile(WORKBOOK).sheet_names:' in s and "Alternative perimeter (" not in s:
        new_block = '''if "Alt_Perimeter" in pd.ExcelFile(WORKBOOK).sheet_names:
    alt = pd.read_excel(WORKBOOK, sheet_name="Alt_Perimeter", nrows=20)
    alt = alt[alt.Company_ID.isin(m.Company_ID)]
    m5 = m.copy()
    for _, a in alt.iterrows():
        i = m5.index[m5.Company_ID == a.Company_ID][0]
        m5.loc[i, "Debt_to_Equity"] = a.Borrowings / (a.Equity_Capital + a.Reserves)
        m5.loc[i, "Interest_Coverage"] = (a.Op_Profit - a.Depreciation) / a.Interest
        m5.loc[i, "EBITDA_Margin"] = a.Op_Profit / a.Sales
        m5.loc[i, "ROA"] = (a.Net_Profit - a.Exceptional_PostTax) / ((a.Total_Assets + a.Total_Assets_Prev) / 2)
        ca, cl = a.get("Current_Assets"), a.get("Current_Liabilities")
        m5.loc[i, "Current_Ratio"] = (ca / cl) if (pd.notna(ca) and pd.notna(cl)) else a.Other_Assets / a.Other_Liabilities
    scen["Alternative perimeter (" + ", ".join(alt.Company_ID) + ")"] = fh(m5, bands, weights)[1]
'''
        s = re.sub(r'if "Alt_Perimeter" in pd\.ExcelFile\(WORKBOOK\)\.sheet_names:.*?scen\["ONGC on consolidated perimeter"\] = fh\(m5, bands, weights\)\[1\]\n',
                   new_block, s, flags=re.S)
    if s != o:
        cell["source"] = s.splitlines(True)
        changed += 1
json.dump(nb, open("notebooks/Financial_Engine_Step2.ipynb", "w"), indent=1)
print("notebook cells changed:", changed)
