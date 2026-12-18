import json, os, sys, hashlib
OUT=sys.argv[1]
B='https://developer.microsoft.com/json-schemas/fabric/item/report/definition'
VC=f'{B}/visualContainer/2.15.0/schema.json'
def w(p,o):
    p=f'{OUT}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8',newline='\n').write(json.dumps(o,indent=2,ensure_ascii=False))
def vid(s): return hashlib.md5(s.encode()).hexdigest()[:20]
def lit(s): return {"expr":{"Literal":{"Value":"'"+s.replace("'","''")+"'"}}}
def litb(b): return {"expr":{"Literal":{"Value":"true" if b else "false"}}}
def ref(e): return {"Expression":{"SourceRef":{"Entity":e}}}
def C(e,p): return {"Column":{**ref(e),"Property":p}}
def M(e,p): return {"Measure":{**ref(e),"Property":p}}
def proj(f,e,p): return {"field":f,"queryRef":f"{e}.{p}","nativeQueryRef":p}
def pc(e,p): return proj(C(e,p),e,p)
def ps(e,p): return {'field':{'Aggregation':{'Expression':{'Column':{**ref(e),'Property':p}},'Function':0}},'queryRef':f'Sum({e}.{p})','nativeQueryRef':f'Sum of {p}'}
def P(k,e,p): return {'M':pm,'S':ps}.get(k,pc)(e,p)
def pm(e,p): return proj(M(e,p),e,p)
def base(name,x,y,wd,h,z=0):
    if y>=60: y+=22
    if h==52: h=64
    return {"$schema":VC,"name":name,"position":{"x":x,"y":y,"z":z,"height":h,"width":wd,"tabOrder":z}}
def titled(v,title):
    o=v['visual'].setdefault('visualContainerObjects',{})
    o['title']=[{"properties":{"show":litb(True),"text":lit(title)}}]
    o['background']=[{"properties":{"show":litb(True),"color":{"solid":{"color":{"expr":{"Literal":{"Value":"'#FFFFFF'"}}}}}}}]
    return v
def textbox(page,key,x,y,wd,h,paras,z=0):
    v=base(vid(page+key),x,y,wd,h,z)
    pr=[]
    for t,size,bold in paras:
        run={"value":t,"textStyle":{"fontSize":f"{size}pt"}}
        if bold: run["textStyle"]["fontWeight"]="bold"
        pr.append({"textRuns":[run]})
    v['visual']={"visualType":"textbox","objects":{"general":[{"properties":{"paragraphs":pr}}]},"drillFilterOtherVisuals":True}
    w(f'pages/{page}/visuals/{v["name"]}/visual.json',v)
def slicer(page,key,x,y,wd,h,e,p,title,mode,multi,z=0):
    v=base(vid(page+key),x,y,wd,h,z)
    obj={"header":[{"properties":{"show":litb(False)}}],"data":[{"properties":{"mode":lit(mode)}}],"selection":[{"properties":{"singleSelect":litb(not multi)}}]}
    v['visual']={"visualType":"slicer","query":{"queryState":{"Values":{"projections":[pc(e,p)]}}},"objects":obj,"drillFilterOtherVisuals":True}
    w(f'pages/{page}/visuals/{v["name"]}/visual.json',titled(v,title))
def card(page,key,x,y,wd,h,e,p,title,z=0):
    v=base(vid(page+key),x,y,wd,h,z)
    v['visual']={"visualType":"card","query":{"queryState":{"Values":{"projections":[pm(e,p)]}}},"drillFilterOtherVisuals":True}
    w(f'pages/{page}/visuals/{v["name"]}/visual.json',titled(v,title))
def SF(k,e,p):
    return M(e,p) if k=='M' else ({'Aggregation':{'Expression':{'Column':{**ref(e),'Property':p}},'Function':0}} if k=='S' else C(e,p))
def sortdef(field,direction):
    return {"sortDefinition":{"sort":[{"field":field,"direction":direction}],"isDefaultSort":True}}
def table(page,key,x,y,wd,h,cols,title,sort=None,totals=False,z=0,name=None):
    v=base(name or vid(page+key),x,y,wd,h,z)
    q={"queryState":{"Values":{"projections":[P(k,e,p) for k,e,p in cols]}}}
    if sort: q.update(sortdef(SF(sort[0],sort[1],sort[2]),sort[3]))
    v['visual']={"visualType":"tableEx","query":q,"objects":{"total":[{"properties":{"totals":litb(totals)}}]},"drillFilterOtherVisuals":True}
    w(f'pages/{page}/visuals/{v["name"]}/visual.json',titled(v,title))
def bar(page,key,x,y,wd,h,cat,vals,title,sort=None,z=0,vtype="clusteredBarChart"):
    v=base(vid(page+key),x,y,wd,h,z)
    q={"queryState":{"Category":{"projections":[pc(*cat)]},"Y":{"projections":[P(k,e,p) for k,e,p in vals]}}}
    if sort: q.update(sortdef(SF(sort[0],sort[1],sort[2]),sort[3]))
    v['visual']={"visualType":vtype,"query":q,"drillFilterOtherVisuals":True}
    if len(vals)==1: v['visual']['objects']={"dataPoint":[{"properties":{"fill":{"solid":{"color":{"expr":{"Literal":{"Value":"'#2A7F62'"}}}}}}}]}
    w(f'pages/{page}/visuals/{v["name"]}/visual.json',titled(v,title))
def matrix(page,key,x,y,wd,h,rows,cols,vals,title,z=0):
    v=base(vid(page+key),x,y,wd,h,z)
    qs={"Rows":{"projections":[pc(*r) for r in rows]},"Values":{"projections":[P(k,e,p) for k,e,p in vals]}}
    if cols: qs["Columns"]={"projections":[pc(*c) for c in cols]}
    v['visual']={"visualType":"pivotTable","query":{"queryState":qs},"drillFilterOtherVisuals":True}
    w(f'pages/{page}/visuals/{v["name"]}/visual.json',titled(v,title))
def page(name,disp):
    w(f'pages/{name}/page.json',{"$schema":f"{B}/page/2.0.0/schema.json","name":name,"displayName":disp,"displayOption":"FitToPage","height":720,"width":1280,"objects":{"background":[{"properties":{"color":{"solid":{"color":{"expr":{"Literal":{"Value":"'#EEF3F1'"}}}}},"transparency":{"expr":{"Literal":{"Value":"0D"}}}}}]}})
PAGES=[("Ranking","1 Ranking"),("Compare","2 Compare"),("Drilldown","3 Company drill-down"),("Scenarios","4 Scenarios and robustness"),("Method","5 Method and limits")]
for n,d in PAGES: page(n,d)
w('pages/pages.json',{"$schema":f"{B}/pagesMetadata/1.0.0/schema.json","pageOrder":[n for n,_ in PAGES],"activePageName":"Ranking"})
FC='fact_composite_inputs'; DC='dim_company'
# ---- Page 1
textbox("Ranking","title",20,8,1240,52,[("NIFTY 50 ESG credit risk: composite credit-ESG score",20,True),("Financial health + Core ESG + Climate risk, 0-100, higher = stronger credit profile",11,False)])
slicer("Ranking","wfin",20,70,260,72,'W Fin','W Fin',"Financial weight (%)","Dropdown",False)
slicer("Ranking","wesg",20,150,260,72,'W ESG','W ESG',"ESG weight (%)","Dropdown",False)
slicer("Ranking","perim",20,230,260,72,FC,'Perimeter',"Perimeter","Dropdown",False)
card("Ranking","wclim",20,312,260,80,FC,'W Climate',"Climate weight (%) = 100 - the other two")
textbox("Ranking","how",20,402,260,294,[("How to use",12,True),("Weights start at 45 / 30 / 25. Pick a financial and an ESG weight from the lists; climate takes the rest. If the two add to more than 100 the visuals go blank.",10,False),("Perimeter: Primary is the scope each company's BRSR uses; Alternative is the other (standalone vs consolidated).",10,False),("A flag in the Note column means the rank depends on the perimeter by 5 points or more.",10,False)])
bar("Ranking","bar",300,70,270,400,(DC,'Short_Name'),[('M',FC,'Composite Score')],"Composite score by company",sort=('M',FC,'Composite Score','Descending'))
table("Ranking","tbl",585,70,675,400,[('C',DC,'Short_Name'),('M',FC,'Composite Score'),('M',FC,'Composite Rank'),('M',FC,'Perimeter Note'),('C',DC,'Sector_Risk_Flag')],"Ranking, flags and perimeter sensitivity",sort=('M',FC,'Composite Rank','Ascending'),name="e2f082e7b10721929b75")
textbox("Ranking","foot",300,490,960,206,[("Key takeaways (default weights, 45/30/25)",12,True),("ITC, HUL and Nestle India rank 1-3; NTPC and Tata Steel are weakest, held back by high climate risk and weaker finances.",10,False),("ONGC is the unstable one: 4th on its standalone perimeter, 7th on consolidated, so read its rank as a range.",10,False),("Disclosure quality (Core ESG) is similar across all nine, so the order is driven mainly by financial health and climate risk.",10,False),("Sector_Risk_Flag is an overlay beside the score and does not change it. The weights are a design choice, tested on page 4.",9,False)])
# ---- Page 2
textbox("Compare","title",20,8,1240,52,[("Compare companies",20,True),("Select companies on the left (Ctrl-click for several). Scores follow the perimeter chosen here.",11,False)])
slicer("Compare","co",20,70,230,350,DC,'Short_Name',"Companies","Basic",True)
slicer("Compare","perim",20,430,230,72,FC,'Perimeter',"Perimeter","Dropdown",False)
bar("Compare","bar",270,70,390,330,(DC,'Short_Name'),[('M',FC,'Financial Score'),('M',FC,'Core ESG Score'),('M',FC,'Climate Score')],"Financial, Core ESG and Climate score",sort=('M',FC,'Financial Score','Descending'))
matrix("Compare","fin",675,70,585,330,[(DC,'Short_Name')],[('fact_fin_ratios','Metric')],[('M','fact_fin_ratios','Ratio Score')],"Financial ratio scores (0-100)")
matrix("Compare","esg",270,420,990,280,[(DC,'Short_Name')],[('fact_esg_pillars','Principle')],[('M','fact_esg_pillars','Pillar Core'),('M','fact_esg_pillars','Pillar Full')],"BRSR principle scores: Core (Essential) and Full, by principle")
# ---- Page 3
textbox("Drilldown","title",20,8,1240,52,[("Company drill-down",20,True),("Pick one company on the left; every table below filters to it. With none selected they show all nine.",11,False)])
slicer("Drilldown","co",20,70,200,420,DC,'Short_Name',"Company","Basic",True)
table("Drilldown","sum",240,70,1020,190,[('C',DC,'Short_Name'),('S','fact_composite_default','Composite'),('S','fact_composite_default','Composite_alt'),('S','fact_composite_default','Rank'),('S','fact_composite_default','Rank_alt'),('S','fact_fin_summary','Financial_Health_Score'),('S','fact_esg_summary','Core_ESG'),('S','fact_esg_summary','Full_ESG'),('S','fact_climate_summary','Climate_Risk_Score')],"Scores at default weights (45/30/25), both perimeters",sort=('C',DC,'Short_Name','Ascending'))
table("Drilldown","esg",240,275,1020,225,[('C',DC,'Short_Name'),('C','fact_esg_indicators','Indicator_ID'),('C','fact_esg_indicators','Indicator_Description'),('C','fact_esg_indicators','Source_Tier'),('C','fact_esg_indicators','Disclosed'),('C','fact_esg_indicators','Indicator_Total'),('C','fact_esg_indicators','Notes')],"BRSR indicators (lowest score first = biggest gaps)",sort=('C','fact_esg_indicators','Indicator_Total','Ascending'))
table("Drilldown","clim",240,515,1020,185,[('C',DC,'Short_Name'),('C','fact_climate_factors','Factor'),('C','fact_climate_factors','Sector_Rating'),('C','fact_climate_factors','Company_Adjustment'),('C','fact_climate_factors','Rating'),('C','fact_climate_factors','Evidence_Type'),('C','fact_climate_factors','Rationale')],"Climate factor ratings (1 low risk - 5 high risk) with evidence",sort=('C','fact_climate_factors','Rating','Descending'))
textbox("Drilldown","note",20,500,200,196,[("Notes",11,True),("Rows marked 'Analyst judgement' in Evidence_Type are my ratings, not measured data. Tata Steel's reported ratios use the company's own definitions.",9,False)])
# ---- Page 4
textbox("Scenarios","title",20,8,1240,52,[("Scenarios and robustness",20,True),("Rank under five weight scenarios, and the spread across 5,000 random weight draws",11,False)])
slicer("Scenarios","perim",20,70,230,72,'fact_scenarios','Perimeter',"Perimeter","Dropdown",False)
textbox("Scenarios","note",20,155,230,545,[("What to look for",12,True),("Companies whose rank barely changes across columns are robust to the weights.",10,False),("Companies whose rank swings (ONGC, Tata Motors, ITC in the climate-heavy case) depend on how you weigh the three scores.",10,False),("Switch the perimeter to see ONGC and Tata Steel move.",10,False),("The random-weight spread pools both perimeters.",10,False)])
matrix("Scenarios","mx",270,70,990,300,[(DC,'Short_Name')],[('fact_scenarios','Scenario')],[('M','fact_scenarios','Scenario Rank')],"Rank by weight scenario (1 = strongest)")
bar("Scenarios","mc",270,385,500,315,(DC,'Short_Name'),[('S','fact_composite_default','MC_score_p5'),('S','fact_composite_default','MC_score_p50'),('S','fact_composite_default','MC_score_p95')],"Composite score: 5th, median and 95th percentile across random weights",sort=('S','fact_composite_default','MC_score_p50','Descending'))
table("Scenarios","mct",785,385,475,315,[('C',DC,'Short_Name'),('C','fact_composite_default','MC_rank_p5'),('C','fact_composite_default','MC_rank_median'),('C','fact_composite_default','MC_rank_p95'),('C','fact_composite_default','P_top3'),('C','fact_composite_default','P_bottom3')],"Random-weight rank range and top/bottom-three odds",sort=('C','fact_composite_default','MC_rank_median','Ascending'))
# ---- Page 5
textbox("Method","title",20,8,1240,52,[("Method and limits",20,True)])
textbox("Method","m1",20,70,610,560,[("How the scores are built",17,True),("Core ESG: 39 BRSR indicators (FY2024-25) on Principles 1, 6 and 8, scored on completeness (40), quality (35) and assurance (25). Core uses the Essential tier.",14,False),("Financial health: debt to equity, interest cover, EBITDA margin, return on assets and current ratio from each company's audited results filing, scored against sector-specific good/poor bands.",14,False),("Climate risk: TCFD-style, sector level. Transition 60% (carbon intensity, policy and carbon pricing, technology) and physical 40% (acute, chronic). Higher score = lower risk.",14,False),("Composite: 45% financial, 30% Core ESG, 25% climate by default; adjustable on page 1.",14,False),("Perimeter: each company is scored on the scope its BRSR uses (standalone or consolidated); the other scope is the Alternative.",14,False),("Source and code: github.com/sajjad-ahmed20/esg-credit-risk-benchmarking",14,False)])
textbox("Method","m2",650,70,610,560,[("Limits to keep in mind",17,True),("Only nine companies, so rankings are indicative, not statistical.",14,False),("Climate scores are sector-level: HUL, Nestle India and Britannia tie. Most climate ratings are analyst judgement, flagged per row on page 3.",14,False),("ITC and ONGC reach the 100 ceiling on financial health, which compresses differences at the top.",14,False),("Core ESG spans only about 70-77, so it separates companies little; the order is driven mainly by financial health and climate.",14,False),("Composite weights are a design choice, not estimated from default data.",14,False),("ONGC and Tata Steel scores swing by 15+ points between standalone and consolidated perimeters; quote their ranks as ranges.",14,False),("Not investment or credit advice. Independent research.",14,False)])
print('ok')
