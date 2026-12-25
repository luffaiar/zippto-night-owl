"""Clean the organizer's v1.1 dataset, build SQLite, and export dashboard facts.
Run from anywhere: python src/build_data.py
"""
from pathlib import Path
import json, sqlite3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT, DASH = ROOT/'data/raw', ROOT/'results', ROOT/'dashboard_data'
DB = ROOT/'data/zippto.sqlite'
START, LAUNCH, END = map(pd.Timestamp, ['2026-08-03','2026-09-28','2026-11-23'])

def build():
    OUT.mkdir(exist_ok=True); DASH.mkdir(exist_ok=True)
    raw = pd.read_csv(RAW/'orders.csv', low_memory=False)
    stores = pd.read_csv(RAW/'stores.csv')
    cust = pd.read_csv(RAW/'customers.csv')
    assignment = pd.read_csv(RAW/'experiment_assignment.csv')
    riders = pd.read_csv(RAW/'riders.csv')
    rider_cost = pd.read_csv(RAW/'cost_rider_by_hour.csv')
    costs = json.loads((RAW/'cost_sheet.json').read_text())
    assert stores.store_id.is_unique and cust.customer_id.is_unique and assignment.customer_id.is_unique
    assert set(cust.customer_id)==set(assignment.customer_id)
    assert assignment.assigned_at.eq(LAUNCH.strftime('%Y-%m-%d')).all()
    d = raw.copy()
    utc = d.created_at.str.endswith('Z')
    assert utc.equals(d.source_system.eq('legacy_pos'))
    d['created_ist'] = pd.to_datetime(d.created_at.where(~utc), errors='raise')
    d.loc[utc,'created_ist'] = pd.to_datetime(d.loc[utc,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    assert d.created_ist.notna().all()
    city_map = stores.set_index('store_id').city
    canon = d.store_id.map(city_map)
    # Check explicit spelling map before accepting canonical store geography.
    aliases={'blr':'Bengaluru','bangalore':'Bengaluru','bengaluru':'Bengaluru',
             'bombay':'Mumbai','mumbai':'Mumbai','gurgaon':'Gurugram','gurugram':'Gurugram',
             'hyd':'Hyderabad','hyderabad':'Hyderabad'}
    assert d.city.str.strip().str.lower().map(aliases).eq(canon).all()
    city_changed = d.city.ne(canon)
    city_audit = (d.loc[city_changed,'city'].value_counts().rename_axis('raw_spelling').reset_index(name='raw_rows'))
    city_audit.to_csv(OUT/'city_aliases.csv',index=False)
    d['city'] = canon
    # All repeated IDs must agree on canonical business fields. No arbitrary conflict resolution.
    compare = [c for c in d if c not in ['source_system','created_at']]
    assert not d[compare].drop_duplicates().duplicated('order_id').any()
    # Prefer app when duplicate app/POS representations exist, then first input row.
    d = d.sort_values('source_system',kind='stable').drop_duplicates('order_id')
    dedup_count = len(raw)-len(d)
    test_count = int(d.is_test.sum())
    retained_utc = int(d.source_system.eq('legacy_pos').sum())
    d=d[~d.is_test].copy()
    cancelled=int(d.status.eq('CANCELLED').sum())
    r=d[d.status.eq('REFUNDED')].copy()
    o=d[d.status.eq('DELIVERED')].copy()
    assert len(o)+len(r)+cancelled==len(d)
    assert r.order_id.str.endswith('-R').all() and r.gmv.lt(0).all()
    assert o.gmv.gt(0).all() and o.delivered_minutes.notna().all()
    r['parent_order_id']=r.order_id.str.removesuffix('-R') if hasattr(r.order_id.str,'removesuffix') else r.order_id.str.replace('-R$','',regex=True)
    check=r.merge(o,left_on='parent_order_id',right_on='order_id',suffixes=('_refund','_order'),validate='many_to_one')
    assert len(check)==len(r) and check.customer_id_refund.eq(check.customer_id_order).all()
    assert check.store_id_refund.eq(check.store_id_order).all()
    assert check.created_ist_refund.ge(check.created_ist_order).all()
    refunds=r.groupby('parent_order_id').gmv.sum().mul(-1)
    o['refund_gmv']=o.order_id.map(refunds).fillna(0)
    assert o.refund_gmv.le(o.gmv+1e-8).all()
    o['net_gmv']=o.gmv-o.refund_gmv
    assert o.created_ist.ge(START).all() and o.created_ist.lt(END).all()
    o['order_date']=o.created_ist.dt.strftime('%Y-%m-%d')
    o['hour']=o.created_ist.dt.hour
    o['hour_band']=np.where(o.hour.lt(4),'Night','Day')
    o['week']=((o.created_ist-START).dt.days//7+1).astype(int)
    o['since_launch']=o.created_ist.ge(LAUNCH).astype(int)
    o['on_time']=o.delivered_minutes.le(o.promised_minutes).astype(int)
    o['rider_cost']=o.hour.map(rider_cost.set_index('hour').rider_cost_per_order)
    o['packaging_cost']=costs['packaging_cost_per_order']
    o['net_revenue']=costs['gross_margin_on_goods']*(o.gmv-o.discount)+o.delivery_fee
    o['variable_margin']=o.net_revenue-o.rider_cost-o.packaging_cost
    o=o.merge(assignment[['customer_id','experiment_group']],on='customer_id',how='left',validate='many_to_one')
    assert o.experiment_group.notna().all()
    assert o.rider_id.isin(riders.rider_id).all()
    night=o[o.since_launch.eq(1)&o.hour_band.eq('Night')]
    enabled=stores[stores.night_enabled].copy()
    assert night.store_id.isin(enabled.store_id).all()
    # Cartesian calendar, not distinct observed order dates: includes idle nights.
    cal=pd.DataFrame({'order_date':pd.date_range(LAUNCH,END-pd.Timedelta(days=1)).strftime('%Y-%m-%d')})
    sn=enabled[['store_id','city']].merge(cal,how='cross')
    sn['week']=((pd.to_datetime(sn.order_date)-START).dt.days//7+1)
    sn=sn.merge(night.groupby(['store_id','order_date']).size().rename('night_orders').reset_index(),how='left',on=['store_id','order_date'],validate='one_to_one')
    sn['night_orders']=sn.night_orders.fillna(0).astype(int)
    sn['store_cost']=costs['night_store_cost_per_store_per_night_inr']
    sn['empty_cost']=np.where(sn.night_orders.eq(0),sn.store_cost,0.)
    o=o.merge(sn[['store_id','order_date','night_orders','store_cost']],on=['store_id','order_date'],how='left',validate='many_to_one')
    o['allocated_store_cost']=np.where(o.hour_band.eq('Night')&o.since_launch.eq(1),o.store_cost/o.night_orders,0.)
    o['allocated_cm']=o.variable_margin-o.allocated_store_cost
    o['refund_adjusted_cm']=o.allocated_cm-costs['gross_margin_on_goods']*o.refund_gmv
    assert np.isclose(o.allocated_store_cost.sum()+sn.empty_cost.sum(),sn.store_cost.sum())
    assert np.isclose(o.refund_gmv.sum(),-r.gmv.sum())
    # Assignment roster with home geography and signup date for balance checks.
    ac=assignment.merge(cust,on='customer_id',validate='one_to_one')
    audit=[
      ('raw_rows',len(raw)),('exact_duplicate_rows',int(raw.duplicated().sum())),
      ('duplicate_rows_removed',dedup_count),('nonidentical_duplicate_rows',dedup_count-int(raw.duplicated().sum())),
      ('rows_after_dedup',len(raw)-dedup_count),('raw_city_alias_rows',int(city_changed.sum())),
      ('raw_utc_rows',int(utc.sum())),('retained_utc_rows_after_dedup',retained_utc),
      ('raw_test_rows',int(raw.is_test.sum())),('test_rows_removed_after_dedup',test_count),
      ('rows_after_test_removal',len(d)),('cancelled_rows_excluded',cancelled),
      ('refund_rows_linked',len(r)),('orphan_refunds',len(r)-len(check)),('delivered_orders',len(o)),
      ('final_city_count',o.city.nunique()),('missing_delivery_minutes',int(o.delivered_minutes.isna().sum())),
      ('enabled_stores',len(enabled)),('store_nights',len(sn)),('empty_store_nights',int(sn.night_orders.eq(0).sum())),
      ('total_store_cost',float(sn.store_cost.sum())),('refund_rows_after_observation_end',int(r.created_ist.ge(END).sum()))]
    aud=pd.DataFrame(audit,columns=['metric','value'])
    aud.to_csv(OUT/'data_quality.csv',index=False)
    if DB.exists(): DB.unlink()
    cols=['order_id','customer_id','store_id','city','created_ist','order_date','hour','hour_band','week','since_launch','gmv','refund_gmv','net_gmv','discount','delivery_fee','promised_minutes','delivered_minutes','on_time','rider_cost','packaging_cost','net_revenue','variable_margin','allocated_store_cost','allocated_cm','refund_adjusted_cm','experiment_group']
    with sqlite3.connect(DB) as con:
        raw[['order_id','source_system','created_at']].to_sql('raw_orders',con,index=False)
        o[cols].to_sql('orders',con,index=False)
        sn.to_sql('store_nights',con,index=False)
        ac.to_sql('assignments',con,index=False)
        aud.to_sql('audit',con,index=False)
        r[['order_id','parent_order_id','created_ist','gmv']].to_sql('refunds',con,index=False)
        con.executescript((ROOT/'sql/schema.sql').read_text())
    # Minimal dashboard facts: no original IDs, precise timestamp, or rider IDs.
    keys={v:i for i,v in enumerate(sorted(ac.customer_id))}
    dash=o[cols].drop(columns=['order_id','created_ist','promised_minutes','delivered_minutes','since_launch']).copy()
    dash['customer_id']=dash.customer_id.map(keys).astype('int32')
    dash.rename(columns={'customer_id':'customer_key'},inplace=True)
    dash.to_parquet(DASH/'orders.parquet',index=False,compression='snappy')
    sn.to_csv(DASH/'store_nights.csv',index=False)
    print(aud.to_string(index=False))
    return o,sn,ac

if __name__=='__main__': build()
