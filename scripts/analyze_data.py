"""Build reproducible KPI reports and independently verify sessions with standard-library CSV."""
from pathlib import Path
import csv,json,statistics,collections,datetime
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; C=ROOT/'data/clean'; R=ROOT/'reports'
def load():
    s=pd.read_csv(C/'fact_session.csv'); e=pd.read_csv(C/'fact_event.csv');
    for name in ['device','channel','region']:
        s=s.merge(pd.read_csv(C/f'dim_{name}.csv'),on=f'{name}_id',validate='many_to_one')
    s=s.merge(pd.read_csv(C/'dim_page.csv').rename(columns={'page_id':'landing_page_id','page':'landing_page'}),on='landing_page_id',validate='many_to_one'); s=s.merge(pd.read_csv(C/'dim_date.csv'),on='date_id',validate='many_to_one'); e=e.merge(pd.read_csv(C/'dim_page.csv'),on='page_id',validate='many_to_one'); return s,e
def metrics(s):
    n=len(s); rate=lambda x:float(x)*100/n if n else 0
    return {'sessions':n,'visitors':int(s.visitor_id.nunique()),'page_views':int(s.page_views.sum()),'bounces':int(s.bounce.sum()),'bounce_rate_pct':rate(s.bounce.sum()),'product_sessions':int(s.product_view.sum()),'cart_sessions':int(s.cart.sum()),'checkout_sessions':int(s.checkout.sum()),'converted_sessions':int(s.converted.sum()),'conversion_rate_pct':rate(s.converted.sum()),'revenue_inr':int(s.revenue.sum()),'avg_duration_seconds':float(s.duration_seconds.mean()) if n else 0,'median_duration_seconds':float(s.duration_seconds.median()) if n else 0,'pages_per_session':float(s.page_views.sum()/n) if n else 0}
def manual(s):
    with (C/'fact_event.csv').open() as f: rows=list(csv.DictReader(f))
    rows.sort(key=lambda r:(r['visitor_id'],datetime.datetime.fromisoformat(r['event_utc']),r['event_id'])); groups=[]
    for row in rows:
        t=datetime.datetime.fromisoformat(row['event_utc'])
        if not groups or row['visitor_id']!=groups[-1][-1]['visitor_id'] or (t-datetime.datetime.fromisoformat(groups[-1][-1]['event_utc'])).total_seconds()>=1800: groups.append([])
        groups[-1].append(row)
    def values(gs):
        out=collections.Counter(); out['sessions']=len(gs)
        for g in gs:
            stage=0
            for r in g:
                typ=r['event_type']; page=r['page_id']; out['page_views']+=typ=='page_view'; out['revenue_inr']+=int(r['revenue'])
                if stage==0 and typ=='page_view' and page=='5': stage=1
                elif stage==1 and typ=='add_to_cart': stage=2
                elif stage==2 and typ=='begin_checkout': stage=3
                elif stage==3 and typ=='purchase': stage=4
            out['bounces']+=len(g)==1 and g[0]['event_type']=='page_view'
            for i,key in enumerate(['product_sessions','cart_sessions','checkout_sessions','converted_sessions'],1):out[key]+=stage>=i
        out['bounce_rate_pct']=100*out['bounces']/len(gs) if gs else 0; out['conversion_rate_pct']=100*out['converted_sessions']/len(gs) if gs else 0; return out
    result=[]
    for label,gs,ss in [('All',groups,s)]+[(f'Device {i}',[g for g in groups if g[0]['device_id']==str(i)],s[s.device_id==i]) for i in [1,2,3]]+[('Boundary fixture',[g for g in groups if g[0]['visitor_id']=='V_BOUNDARY'],s[s.visitor_id=='V_BOUNDARY'])]:
        p=metrics(ss)
        for k,v in values(gs).items(): result.append([label,k,v,p[k],'PASS' if abs(v-p[k])<1e-9 else 'FAIL'])
    df=pd.DataFrame(result,columns=['segment','metric','pure_python','pandas','status']); df.to_csv(R/'manual_verification.csv',index=False); assert (df.status=='PASS').all(); assert len([g for g in groups if g[0]['visitor_id']=='V_BOUNDARY'])==2; print('Manual checks:',len(df))
def main():
    s,e=load(); k=metrics(s); monthly=s.groupby('year_month').agg(sessions=('session_id','size'),converted=('converted','sum'),revenue=('revenue','sum')); monthly['mom_growth_pct']=monthly.sessions.pct_change()*100; monthly.to_csv(R/'monthly.csv'); k['latest_mom_growth_pct']=float(monthly.mom_growth_pct.iloc[-1]); k['top_channel_share_pct']=float(s.channel.value_counts(normalize=True).iloc[0]*100)
    (R/'kpis.json').write_text(json.dumps(k,indent=2));
    for d in ['device','channel','region','landing_page']:
        g=s.groupby(d).agg(sessions=('session_id','size'),bounces=('bounce','sum'),converted=('converted','sum'),revenue=('revenue','sum')); g['bounce_rate_pct']=100*g.bounces/g.sessions; g['conversion_rate_pct']=100*g.converted/g.sessions; g.to_csv(R/f'by_{d}.csv')
    e[e.event_type=='page_view'].page.value_counts().rename('page_views').to_csv(R/'top_pages.csv'); manual(s); print(json.dumps(k,indent=2))
if __name__=='__main__':main()
