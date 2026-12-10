"""Build tidy tables for the Power BI dashboard from data/outputs/*.csv. Run from the repo root."""
import pandas as pd, re
O='data/outputs/'; P='powerbi/data/'
rd=lambda f:pd.read_csv(O+f,keep_default_na=False)
comp=rd('composite_scores.csv'); esg=rd('esg_company_scores.csv'); fs=rd('fin_scores.csv'); fm=rd('fin_metrics.csv')
cl=rd('climate_scores.csv'); ind=rd('esg_indicator_long.csv'); sens=rd('composite_sensitivity.csv')
mat=pd.read_csv('data/inputs/climate_sector_matrix.csv')
def basis(n):
    n=n.lower(); return 'Standalone' if 'standalone' in n else ('Consolidated' if 'consolidated' in n else 'Not stated')
def short(n):
    n=re.split(r' \(',n)[0]
    return {'NTPC Limited':'NTPC'}.get(n,n)
OVERRIDE={'POWERGRID':'Consolidated'}  # model workbook labels POWERGRID as consolidated; its name carries no label
alt={'Standalone':'Consolidated','Consolidated':'Standalone','Not stated':'Not stated'}
d=comp[['Company_ID','Company_Name','Sector','Sector_Risk_Flag']].copy()
d['Short_Name']=d.Company_Name.map(short); d['Primary_Perimeter']=[OVERRIDE.get(c,basis(n)) for c,n in zip(d.Company_ID,d.Company_Name)]; d['Alternative_Perimeter']=d.Primary_Perimeter.map(alt)
d=d.merge(cl[['Company_ID','Group']].rename(columns={'Group':'Climate_Group'}),on='Company_ID').merge(esg[['Company_ID','Disclosure_Scope','Sector_Risk_Note']],on='Company_ID')
d.to_csv(P+'dim_company.csv',index=False)
# inputs for slider-driven composite: one row per company and perimeter
a=comp[['Company_ID','Fin','ESG','Clim']].rename(columns={'Fin':'Financial','ESG':'Core_ESG','Clim':'Climate'}); a['Perimeter']='Primary'
b=comp[['Company_ID','Fin_alt','ESG','Clim']].rename(columns={'Fin_alt':'Financial','ESG':'Core_ESG','Clim':'Climate'}); b['Perimeter']='Alternative'
pd.concat([a,b])[['Company_ID','Perimeter','Financial','Core_ESG','Climate']].to_csv(P+'fact_composite_inputs.csv',index=False)
comp[['Company_ID','Composite','Composite_alt','Comp_low','Comp_high','Rank','Rank_alt','MC_score_p5','MC_score_p50','MC_score_p95','MC_rank_p5','MC_rank_median','MC_rank_p95','P_top3','P_bottom3']].to_csv(P+'fact_composite_default.csv',index=False)
# scenarios long
sc=sens[[c for c in sens.columns if '(rank)' not in c]].melt(id_vars='Company_ID',var_name='Scenario_Perimeter',value_name='Score')
rk=sens[['Company_ID']+[c for c in sens.columns if '(rank)' in c]].melt(id_vars='Company_ID',var_name='k',value_name='Rank'); rk['Scenario_Perimeter']=rk.k.str.replace(' (rank)','',regex=False)
sc=sc.merge(rk[['Company_ID','Scenario_Perimeter','Rank']],on=['Company_ID','Scenario_Perimeter'])
sc['Perimeter']=sc.Scenario_Perimeter.map(lambda s:'Alternative' if 'alt perimeter' in s else 'Primary'); sc['Scenario']=sc.Scenario_Perimeter.str.replace(' [alt perimeter]','',regex=False)
sc[['Company_ID','Scenario','Perimeter','Score','Rank']].to_csv(P+'fact_scenarios.csv',index=False)
pd.DataFrame([('Base 45/30/25',.45,.30,.25),('Equal weights',1/3,1/3,1/3),('Financial-heavy 60/25/15',.60,.25,.15),('ESG-heavy 30/45/25',.30,.45,.25),('Climate-heavy 30/25/45',.30,.25,.45)],
  columns=['Scenario','W_Financial','W_ESG','W_Climate']).to_csv(P+'dim_scenario.csv',index=False)
# ESG pillars long
rows=[]
for r in esg.itertuples():
    for lvl,vals in [('Full',{'P1':r.P1,'P6':r.P6,'P8':r.P8}),('Core',{'P1':r.Core_P1,'P6':r.Core_P6,'P8':r.Core_P8})]:
        for k,v in vals.items(): rows.append((r.Company_ID,lvl,k,v))
pd.DataFrame(rows,columns=['Company_ID','Level','Principle','Score']).to_csv(P+'fact_esg_pillars.csv',index=False)
esg[['Company_ID','Full_ESG','Core_ESG','Leadership_Score','Avg_Completeness_of_40','Avg_Quality_of_35','Avg_Verification_of_25','Core_ESG_Rank']].to_csv(P+'fact_esg_summary.csv',index=False)
ind.to_csv(P+'fact_esg_indicators.csv',index=False)
# financial ratios long
M=['Debt_to_Equity','Interest_Coverage','EBITDA_Margin','ROA','Current_Ratio']
x=fm.melt(id_vars='Company_ID',value_vars=M,var_name='Metric',value_name='Value')
y=fs.melt(id_vars='Company_ID',value_vars=[m+'_score' for m in M],var_name='Metric',value_name='Score'); y['Metric']=y.Metric.str.replace('_score','')
x.merge(y,on=['Company_ID','Metric']).to_csv(P+'fact_fin_ratios.csv',index=False)
fs[['Company_ID','Financial_Health_Score','Rank']].to_csv(P+'fact_fin_summary.csv',index=False)
# climate factors long with evidence
F=['CARB','POL','TECH','ACUTE','CHRONIC']
cf=cl.melt(id_vars=['Company_ID','Group'],value_vars=[f+'_rating' for f in F],var_name='Factor_ID',value_name='Rating'); cf['Factor_ID']=cf.Factor_ID.str.replace('_rating','')
cf=cf.merge(mat[['Group','Factor_ID','Pillar','Factor','Rating_1to5','Evidence_Type','Rationale','Source']],on=['Group','Factor_ID']).rename(columns={'Rating_1to5':'Sector_Rating'})
cf['Company_Adjustment']=cf.Rating-cf.Sector_Rating
cf.drop(columns='Group').to_csv(P+'fact_climate_factors.csv',index=False)
cl[['Company_ID','Transition_score','Physical_score','Climate_Risk_Score','Rank','Tied_with_others']].to_csv(P+'fact_climate_summary.csv',index=False)
print('tables written:',len(__import__('os').listdir(P)))
