"""Generate fictional web analytics events. No external data or personal identifiers."""
from pathlib import Path
import random, csv, math
from datetime import datetime, timedelta, timezone
ROOT=Path(__file__).resolve().parents[1]; RAW=ROOT/'data/raw'; REPORT=ROOT/'reports'
SEED=42; N=12000; START=datetime(2024,1,1,tzinfo=timezone.utc); END=datetime(2026,1,1,tzinfo=timezone.utc)
DEV=['Desktop','Mobile','Tablet']; CHANNEL=['Organic','Paid Search','Social','Direct','Email','Referral']; REGION=['North','South','East','West','Unknown']; PAGES=['Home','Offers','Electronics','Fashion','Product','Cart','Checkout','Confirmation']
def write(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def main():
    rng=random.Random(SEED); RAW.mkdir(parents=True,exist_ok=True); REPORT.mkdir(exist_ok=True)
    for name,values in [('device',DEV),('channel',CHANNEL),('region',REGION),('page',PAGES)]:
        write(RAW/f'dim_{name}.csv',[{f'{name}_id':i+1,name:v} for i,v in enumerate(values)])
    dates=[START+timedelta(days=i) for i in range((END-START).days)]
    write(RAW/'dim_date.csv',[{'date_id':int(d.strftime('%Y%m%d')),'date_value':d.date().isoformat(),'year':d.year,'month':d.month,'year_month':d.strftime('%Y-%m')} for d in dates])
    events=[]; manifest=[]; offsets=[0,330,-300,60]; used=set()
    def event(v,t,dev,ch,reg,page,kind,amount=0,ua='Browser',off=0):
        return dict(event_id=f'E{len(events)+1:07}',visitor_id=v,event_time=t.astimezone(timezone(timedelta(minutes=off))).isoformat(),device=dev,channel=ch,region=reg,page=page,event_type=kind,revenue=amount,user_agent=ua)
    weights=[1.0+(.45 if d.month in (10,11,12) else 0)+.15*(d.year-2024) for d in dates]
    for i in range(N):
        # A visitor can return, but never twice on the same UTC day.
        d=rng.choices(dates,weights=weights,k=1)[0]; v=f'V{rng.randrange(1,6501):05}'
        while (v,d.date()) in used: v=f'V{rng.randrange(1,6501):05}'
        used.add((v,d.date())); t=d+timedelta(minutes=rng.randrange(60,1320)); dev=rng.choices(DEV,[32,60,8])[0]; ch=rng.choices(CHANNEL,[30,20,20,15,10,5])[0]; reg=rng.choice(REGION[:-1]); landing=rng.choice(PAGES[:4]); off=rng.choice(offsets)
        seq=[(landing,'page_view',0)]
        p=.74-(.10 if dev=='Mobile' else 0)-(.10 if ch=='Social' else 0)+(.10 if ch=='Email' else 0)-(.09 if landing=='Offers' else 0)
        if rng.random()<p:
            seq.append(('Product','page_view',0))
            if rng.random()<.49+(.08 if ch=='Email' else 0):
                seq.append(('Cart','add_to_cart',0))
                if rng.random()<.72-(.10 if dev=='Mobile' else 0):
                    seq.append(('Checkout','begin_checkout',0))
                    if rng.random()<.74-(.13 if dev=='Mobile' else 0): seq.append(('Confirmation','purchase',rng.randrange(400,12001)))
        for page,kind,amt in seq:
            events.append(event(v,t,dev,ch,reg,page,kind,amt,off=off)); t+=timedelta(seconds=rng.randrange(20,241))
    # Explicit boundary fixture: equivalent times expressed in different offsets; 29m59s then exactly 30m.
    t=datetime(2025,6,15,10,tzinfo=timezone.utc)
    for secs,off,page in [(0,330,'Home'),(1799,-300,'Product'),(3599,60,'Home')]: events.append(event('V_BOUNDARY',t+timedelta(seconds=secs),'Desktop','Direct','North',page,'page_view',off=off))
    good=len(events)
    # Non-overlapping corruption sets, except the duplicate copies are deliberately exact.
    indices=rng.sample(range(good-3),210); pos=0
    def mutate(issue,n,key,val):
        nonlocal pos
        for j in indices[pos:pos+n]: events[j][key]=val(events[j][key]) if callable(val) else val
        pos+=n; manifest.append({'issue':issue,'rows_injected':n})
    mutate('missing_region',60,'region',''); mutate('device_normalized',60,'device',lambda v:' '+v.lower()+' '); mutate('invalid_timestamp',30,'event_time','not-a-date'); mutate('invalid_page',20,'page','Missing page'); mutate('invalid_device',20,'device','Console'); mutate('missing_visitor',20,'visitor_id','')
    for i in range(20): events.append(event(f'BAD{i}',START,'Mobile','Direct','North','Home','page_view',-10))
    manifest.append({'issue':'invalid_revenue','rows_injected':20})
    for i in range(20): events.append(event(f'BADK{i}',START,'Mobile','Direct','North','Home','unknown'))
    manifest.append({'issue':'invalid_event_type','rows_injected':20})
    # Bots explicitly identifiable from synthetic UA, not an ML claim.
    for i in range(300):
        for j in range(4): events.append(event(f'BOT{i:04}',START+timedelta(days=i,seconds=j),'Desktop','Direct','North','Home','page_view',ua='SyntheticBot'))
    manifest.append({'issue':'bot_traffic','rows_injected':1200})
    # Duplicate copies of unmodified records only.
    for j in rng.sample([j for j in range(good-3) if j not in indices],100): events.append(events[j].copy())
    manifest.append({'issue':'duplicate_event','rows_injected':100}); rng.shuffle(events)
    write(RAW/'events.csv',events); write(REPORT/'injected_issues_manifest.csv',manifest); print(f'Generated {len(events):,} raw events')
if __name__=='__main__': main()
