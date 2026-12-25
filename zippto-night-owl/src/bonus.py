"""Bonus: day behaviour and transparent four-week forecast with rolling backtest."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from scipy import stats
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results'
def run():
    with sqlite3.connect(ROOT/'data/zippto.sqlite') as con:
        orders=pd.read_sql_query('SELECT * FROM orders',con)
        roster=pd.read_sql_query('SELECT customer_id, experiment_group FROM assignments',con)
    post=orders[orders.since_launch.eq(1)]
    night=post[post.hour_band.eq('Night')]
    u=roster.copy()
    u['night_orders']=u.customer_id.map(night.groupby('customer_id').size()).fillna(0)
    u['post_day_orders']=u.customer_id.map(post[post.hour_band.eq('Day')].groupby('customer_id').size()).fillna(0)
    u['pre_day_orders']=u.customer_id.map(orders[orders.since_launch.eq(0)].groupby('customer_id').size()).fillna(0)
    u['cohort']=np.where(u.night_orders.gt(0),'Night user','No night orders')
    u['day_change']=u.post_day_orders-u.pre_day_orders
    u.groupby('cohort').agg(users=('customer_id','size'),pre_day_orders_per_user=('pre_day_orders','mean'),post_day_orders_per_user=('post_day_orders','mean'),change_per_user=('day_change','mean')).to_csv(OUT/'day_behaviour.csv')
    u.groupby('experiment_group').agg(users=('customer_id','size'),pre_day_orders_per_user=('pre_day_orders','mean'),post_day_orders_per_user=('post_day_orders','mean'),change_per_user=('day_change','mean')).to_csv(OUT/'day_spillover.csv')
    y=night.groupby('week').size().reindex(range(9,17),fill_value=0).astype(float)
    funcs={'Last week':lambda a: a[-1], 'Trailing 4-week mean':lambda a:np.mean(a[-4:]),
           'Linear trend':lambda a:np.polyval(np.polyfit(np.arange(len(a)),a,1),len(a))}
    # Rolling-origin one-step forecasts for weeks 13-16; tiny training window.
    errors={name:[] for name in funcs}
    for i in range(4,len(y)):
        for name,fn in funcs.items(): errors[name].append(float(y.iloc[i]-fn(y.to_numpy()[:i])))
    bt=pd.DataFrame([{'model':k,'MAE':np.mean(np.abs(v)),'RMSE':np.sqrt(np.mean(np.square(v)))} for k,v in errors.items()]).sort_values('MAE')
    bt.to_csv(OUT/'forecast_backtest.csv',index=False)
    model=bt.iloc[0]['model']; history=list(y); future=[]
    # Recursive forecasts; approximate 95% prediction range from rolling errors,
    # t multiplier and sqrt(h) widening. Not calibrated with 4 residuals.
    residuals=np.array(errors[model]); rmse=np.sqrt(np.mean(residuals**2))
    for h in range(1,5):
        point=max(0.,float(funcs[model](np.array(history))));history.append(point)
        radius=stats.t.ppf(.975,len(residuals)-1)*rmse*np.sqrt(h)
        future.append({'week':16+h,'week_start':(pd.Timestamp('2026-08-03')+pd.Timedelta(weeks=15+h)).date(),
                       'model':model,'forecast_orders':round(point),'approx_low':round(max(0,point-radius)),'approx_high':round(point+radius)})
    pd.DataFrame(future).to_csv(OUT/'forecast.csv',index=False)
    y.rename('night_orders').to_csv(OUT/'historical_night_orders.csv')
    print(bt.to_string(index=False));print(pd.DataFrame(future).to_string(index=False))
if __name__=='__main__': run()
