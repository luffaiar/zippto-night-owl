"""Independent raw-data check, SQL reconciliation and dashboard filter tests."""
import sqlite3,json
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
raw=pd.read_csv(ROOT/'data/raw/orders.csv')
assert len(raw)==340249
assert len(raw)-raw.order_id.nunique()==3702
assert raw.created_at.str.endswith('Z').sum()==102224
x=raw.drop_duplicates('order_id')
o=x[(x.status=='DELIVERED')&~x.is_test].copy()
assert len(o)==316981
assert x[(x.status=='REFUNDED')&~x.is_test].shape[0]==10005
# Independent raw IST computation, not dependent on the production normalizer.
# Python datetime parses Z as UTC and legacy offset, while app text is already IST.
from datetime import datetime,timedelta
o['ist']=o.created_at.map(lambda v:datetime.fromisoformat(v.replace('Z','')).replace(tzinfo=None)+(timedelta(hours=5,minutes=30) if v.endswith('Z') else timedelta()))
l=o[o.ist>=datetime(2026,9,28)]; night=l[l.ist.dt.hour.isin([0,1,2,3])]
assert len(l)==173726 and len(night)==29343
assert np.isclose(night.gmv.mean(),475.078694,atol=.01)
with sqlite3.connect(ROOT/'data/zippto.sqlite') as c:
    assert c.execute('SELECT COUNT(*) FROM orders').fetchone()[0]==len(o)
    assert c.execute("SELECT COUNT(*) FROM night_orders").fetchone()[0]==len(night)
    assert c.execute('SELECT COUNT(*) FROM store_nights').fetchone()[0]==896
    assert c.execute('SELECT SUM(store_cost) FROM store_nights').fetchone()[0]==2060800
    assert c.execute('SELECT COUNT(*) FROM store_nights WHERE night_orders=0').fetchone()[0]==0
    total=c.execute('SELECT SUM(total_cm) FROM city_band_economics WHERE hour_band="Night"').fetchone()[0]
    assert np.isclose(total,-631513.4296)
    # Inject an idle store-night in a transaction; view must charge the 2300 even without orders.
    c.execute('BEGIN')
    c.execute("INSERT INTO store_nights (store_id,city,order_date,week,night_orders,store_cost,empty_cost) VALUES ('S_TEST_IDLE','Bengaluru','2026-09-28',9,0,2300,2300)")
    after=c.execute('SELECT SUM(total_cm) FROM city_band_economics WHERE hour_band="Night"').fetchone()[0]
    assert np.isclose(after,total-2300)
    c.rollback()
    assert np.isclose(c.execute('SELECT SUM(refund_gmv) FROM orders').fetchone()[0],-c.execute('SELECT SUM(gmv) FROM refunds').fetchone()[0])
    assert c.execute('SELECT COUNT(*) FROM assignments').fetchone()[0]==42000
    dash=json.loads((ROOT/'dashboard_data/dashboard.json').read_text())
    assert len(dash['views'])==5*3*18*3
    for key in ['All cities|All hours|Since launch|All groups','Hyderabad|Night|Since launch|All groups','Mumbai|Day|Week 16|control','All cities|Night|Week 1|All groups','Bengaluru|Night|Week 12|free_delivery']:
        city,band,week,group=key.split('|')
        wh=[];params=[]
        if city!='All cities':wh.append('city=?');params.append(city)
        if band!='All hours':wh.append('hour_band=?');params.append(band)
        if week=='Since launch':wh.append('since_launch=1')
        elif week!='All 16 weeks':wh.append('week=?');params.append(int(week.split()[-1]))
        if group!='All groups':wh.append('experiment_group=?');params.append(group)
        query='SELECT * FROM orders'+(' WHERE '+' AND '.join(wh) if wh else '')
        d=pd.read_sql_query(query,c,params=params);v=dash['views'][key]['kpi']
        assert len(d)==v['orders'] and np.isclose(d.gmv.sum(),v['gmv'])
        if len(d):
            assert np.isclose(d.allocated_cm.mean(),v['cm_per_order'],atol=.005)
            assert np.isclose(d.on_time.mean()*100,v['on_time'],atol=.0001)
            assert np.isclose(d.customer_id.value_counts().ge(2).mean()*100,v['repeat_rate'],atol=.0001)
print('PASS: raw dedup/UTC, independent IST/frequency, refunded-value, store calendar incl. synthetic idle cost, assigned population, dashboard filters.')
