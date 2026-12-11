"""Generate a Power BI project (.pbip, TMDL semantic model + blank PBIR report) from powerbi/data.
Usage: python3 tools/build_pbip.py "<absolute Windows path to powerbi\\data>" <output_dir>
Untested against Power BI Desktop: if it refuses to open, send back the exact error text."""
import sys, os, json, pandas as pd
DATA_WIN=sys.argv[1]; OUT=sys.argv[2]; NAME='NIFTY50_ESG_Credit_Risk'
SRC='powerbi/data/'
TABLES=['dim_company','dim_scenario','fact_composite_inputs','fact_composite_default','fact_scenarios','fact_esg_summary','fact_esg_pillars',
        'fact_esg_indicators','fact_fin_summary','fact_fin_ratios','fact_climate_summary','fact_climate_factors']
def w(path,txt):
    os.makedirs(os.path.dirname(path),exist_ok=True); open(path,'w',encoding='utf-8',newline='\n').write(txt)
sm=f'{OUT}/{NAME}.SemanticModel'; rp=f'{OUT}/{NAME}.Report'
w(f'{OUT}/{NAME}.pbip',json.dumps({"version":"1.0","artifacts":[{"report":{"path":f"{NAME}.Report"}}],"settings":{"enableAutoRecovery":True}},indent=2))
w(f'{sm}/definition.pbism',json.dumps({"version":"4.0","settings":{}},indent=2))
w(f'{sm}/definition/database.tmdl','database\n\tcompatibilityLevel: 1600\n')
w(f'{sm}/definition/expressions.tmdl',f'expression DataFolder = "{DATA_WIN}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')
MEAS={
'W Climate':("100 - [W Fin Value] - [W ESG Value]",'0'),
'Weights Valid':("IF([W Climate] >= 0, 1, 0)",'0'),
'Selected Perimeter':('SELECTEDVALUE(fact_composite_inputs[Perimeter], "Primary")',None),
'Composite Score':('''IF([Weights Valid] = 0, BLANK(),
VAR p  = [Selected Perimeter]
VAR wf = [W Fin Value] / 100
VAR we = [W ESG Value] / 100
VAR wc = [W Climate] / 100
RETURN CALCULATE(
    SUMX(fact_composite_inputs,
         wf * fact_composite_inputs[Financial] + we * fact_composite_inputs[Core_ESG] + wc * fact_composite_inputs[Climate]),
    fact_composite_inputs[Perimeter] = p))''','0.0'),
'Composite Rank':('''IF(ISBLANK([Composite Score]), BLANK(),
RANKX(ALLSELECTED(dim_company[Company_ID]), [Composite Score], , DESC, Skip))''','0'),
'Composite Primary':('''VAR wf = [W Fin Value] / 100
VAR we = [W ESG Value] / 100
VAR wc = [W Climate] / 100
RETURN CALCULATE(
    SUMX(fact_composite_inputs, wf * fact_composite_inputs[Financial] + we * fact_composite_inputs[Core_ESG] + wc * fact_composite_inputs[Climate]),
    fact_composite_inputs[Perimeter] = "Primary")''','0.0'),
'Composite Alternative':('''VAR wf = [W Fin Value] / 100
VAR we = [W ESG Value] / 100
VAR wc = [W Climate] / 100
RETURN CALCULATE(
    SUMX(fact_composite_inputs, wf * fact_composite_inputs[Financial] + we * fact_composite_inputs[Core_ESG] + wc * fact_composite_inputs[Climate]),
    fact_composite_inputs[Perimeter] = "Alternative")''','0.0'),
'Perimeter Gap':('ABS([Composite Primary] - [Composite Alternative])','0.0'),
'Perimeter Note':('''IF([Perimeter Gap] >= 5,
    "Perimeter-sensitive: " & FORMAT([Composite Alternative], "0.0") & " on " & MAX(dim_company[Alternative_Perimeter]),
    "")''',None),
}
def q(n): return "'"+n+"'" if (' ' in n or '-' in n) else n
for t in TABLES:
    d=pd.read_csv(SRC+t+'.csv'); cols=[]; types=[]
    for c in d.columns:
        k=d[c].dtype
        if str(k).startswith('int'): tm,mt,sb='int64','Int64.Type','sum'
        elif str(k).startswith('float'): tm,mt,sb='double','type number','sum'
        else: tm,mt,sb='string','type text','none'
        cols.append((c,tm,sb)); types.append(f'{{"{c}", {mt}}}')
    L=[f'table {q(t)}','']
    for c,tm,sb in cols:
        L+= [f'\tcolumn {q(c)}',f'\t\tdataType: {tm}',f'\t\tsummarizeBy: {sb}',f'\t\tsourceColumn: {c}','']
    if t=='fact_composite_inputs':
        for n,(e,f) in MEAS.items():
            ex='\n'.join('\t\t\t'+l for l in e.split('\n'))
            L+=[f'\tmeasure {q(n)} =',ex]+([f'\t\tformatString: {f}'] if f else [])+['']
    L+=[f'\tpartition {q(t)} = m','\t\tmode: import','\t\tsource =','\t\t\t\tlet',
        f'\t\t\t\t\tSource = Csv.Document(File.Contents(DataFolder & "\\{t}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '\t\t\t\t\tHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        f'\t\t\t\t\tTyped = Table.TransformColumnTypes(Headers, {{{", ".join(types)}}})','\t\t\t\tin','\t\t\t\t\tTyped','']
    w(f'{sm}/definition/tables/{t}.tmdl','\n'.join(L))
# what-if parameter tables
for nm,default,meas in [('W Fin',45,'W Fin Value'),('W ESG',30,'W ESG Value')]:
    w(f'{sm}/definition/tables/{nm}.tmdl',f"table '{nm}'\n\n\tcolumn '{nm}'\n\t\tdataType: int64\n\t\tformatString: 0\n\t\tsummarizeBy: none\n\t\tsourceColumn: [Value]\n\n"
      f"\tmeasure '{meas}' = SELECTEDVALUE('{nm}'[{nm}], {default})\n\t\tformatString: 0\n\n\tpartition '{nm}' = calculated\n\t\tmode: import\n\t\tsource = GENERATESERIES(0, 100, 5)\n")
REL=[('fact_composite_inputs','dim_company'),('fact_composite_default','dim_company'),('fact_scenarios','dim_company'),('fact_esg_summary','dim_company'),
     ('fact_esg_pillars','dim_company'),('fact_esg_indicators','dim_company'),('fact_fin_summary','dim_company'),('fact_fin_ratios','dim_company'),
     ('fact_climate_summary','dim_company'),('fact_climate_factors','dim_company')]
import uuid
w(f'{sm}/definition/relationships.tmdl','\n'.join(f'relationship {uuid.uuid4()}\n\tfromColumn: {a}.Company_ID\n\ttoColumn: {b}.Company_ID\n' for a,b in REL))
refs=''.join(f'ref table {q(t)}\n' for t in TABLES+['W Fin','W ESG'])
w(f'{sm}/definition/model.tmdl',"model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\n"+refs+"\nref expression DataFolder\n")
# blank PBIR report bound to the model
w(f'{rp}/definition.pbir',json.dumps({"version":"4.0","datasetReference":{"byPath":{"path":f"../{NAME}.SemanticModel"}}},indent=2))
B='https://developer.microsoft.com/json-schemas/fabric/item/report/definition'
w(f'{rp}/definition/version.json',json.dumps({"$schema":f"{B}/versionMetadata/1.0.0/schema.json","version":"2.0.0"},indent=2))
w(f'{rp}/definition/report.json',json.dumps({"$schema":f"{B}/report/3.0.0/schema.json","themeCollection":{"baseTheme":{"name":"CY24SU10","reportVersionAtImport":{"visual":"1.8.50","report":"2.0.50","page":"1.3.50"},"type":"SharedResources"}},"layoutOptimization":"None"},indent=2))
w(f'{rp}/definition/pages/pages.json',json.dumps({"$schema":f"{B}/pagesMetadata/1.0.0/schema.json","pageOrder":["Ranking"],"activePageName":"Ranking"},indent=2))
w(f'{rp}/definition/pages/Ranking/page.json',json.dumps({"$schema":f"{B}/page/2.0.0/schema.json","name":"Ranking","displayName":"Ranking","displayOption":"FitToPage","height":720,"width":1280},indent=2))
w(f'{OUT}/.gitignore','**/.pbi/localSettings.json\n**/.pbi/cache.abf\n')
print('written to',OUT)
