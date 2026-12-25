"""Precompute exact dashboard metrics for every filter combination.
Public artifact contains aggregates only, no raw orders or original identifiers.
"""
from pathlib import Path
import itertools,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'dashboard_data'

def metric(d,extra=0.):
    n=len(d)
    if not n:
        return {'orders':0,'gmv':0.,'net_gmv':0.,'aov':None,'cm_per_order':None,
                'repeat_rate':None,'on_time':None,'refund_rate':None,'total_cm':-float(extra)}
    counts=d.customer_key.value_counts()
    gmv=d.gmv.sum()
    cm=d.allocated_cm.sum()-extra
    return dict(orders=n,gmv=round(float(gmv),2),net_gmv=round(float(d.net_gmv.sum()),2),
                aov=round(float(gmv/n),2),cm_per_order=round(float(cm/n),2),
                repeat_rate=round(float(100*counts.ge(2).mean()),4),
                on_time=round(float(100*d.on_time.mean()),4),
                refund_rate=round(float(100*d.refund_gmv.sum()/gmv),4),total_cm=round(float(cm),2))

def run():
    o=pd.read_parquet(D/'orders.parquet')
    sn=pd.read_csv(D/'store_nights.csv')
    # All calendar nights are billed. Idle costs are zero in this version;
    # group-filtered idle costs would need a separately disclosed allocation policy.
    assert sn.empty_cost.sum()==0
    cities=['All cities']+sorted(o.city.unique())
    bands=['All hours','Night','Day']
    weeks=['Since launch','All 16 weeks']+[f'Week {i}' for i in range(1,17)]
    groups=['All groups','control','free_delivery']
    output={'filters':{'city':cities,'band':bands,'week':weeks,'group':groups},'views':{}}
    for city,band,week,group in itertools.product(cities,bands,weeks,groups):
        w=o
        if city!='All cities':w=w[w.city.eq(city)]
        if band!='All hours':w=w[w.hour_band.eq(band)]
        if week=='Since launch':w=w[w.week.ge(9)]
        elif week!='All 16 weeks':w=w[w.week.eq(int(week.split()[-1]))]
        if group!='All groups':w=w[w.experiment_group.eq(group)]
        k='|'.join([city,band,week,group])
        output['views'][k]={'kpi':metric(w),
          'weeks':[{'week':int(i),**metric(x)} for i,x in w.groupby('week',sort=True)],
          'hours':[{'hour':int(i),'orders':len(x),'cm_per_order':round(float(x.allocated_cm.mean()),2)} for i,x in w.groupby('hour',sort=True)],
          'cities':[{'city':i,**metric(x)} for i,x in w.groupby('city')],
          'stores':[{'city':c,'store':s,**metric(x)} for (c,s),x in w.groupby(['city','store_id'])]}
    (D/'dashboard.json').write_text(json.dumps(output,separators=(',',':'),allow_nan=False))
    print('Dashboard views:',len(output['views']), 'file bytes:',(D/'dashboard.json').stat().st_size)
if __name__=='__main__':run()
