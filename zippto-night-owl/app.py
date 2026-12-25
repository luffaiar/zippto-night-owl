"""Streamlit dashboard: run streamlit run app.py (no private order data needed)."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto | Night Owl",page_icon="🌙",layout="wide")
@st.cache_data
def load():
    return json.loads((ROOT/'dashboard_data/dashboard.json').read_text())
data=load()
st.title("Zippto Night Owl")
st.caption("Business performance • 3 August – 22 November 2026 • IST • Delivered orders only")
a,b,c,d=st.columns(4)
city=a.selectbox("City",data['filters']['city'])
band=b.selectbox("Hour band",data['filters']['band'])
week=c.selectbox("Week",data['filters']['week'])
group=d.selectbox("Experiment group",data['filters']['group'],format_func=lambda s:s.replace('_',' ').title())
v=data['views']['|'.join([city,band,week,group])]; k=v['kpi']
def money(x): return '—' if x is None else f'₹{x:,.2f}'
def pct(x): return '—' if x is None else f'{x:.2f}%'
def count(x): return f'{x:,}'
cards=[('Delivered orders',count(k['orders'])),('Gross GMV',money(k['gmv'])),('AOV',money(k['aov'])),('CM / order',money(k['cm_per_order'])),('Repeat rate',pct(k['repeat_rate'])),('On-time',pct(k['on_time']))]
for col,(name,value) in zip(st.columns(6),cards):col.metric(name,value)
st.caption(f"Net GMV: {money(k['net_gmv'])}   •   Refund rate: {pct(k['refund_rate'])}   •   Total contribution: {money(k['total_cm'])}")
if week in [f'Week {i}' for i in range(1,9)] or week=='All 16 weeks':
    st.info("Weeks 1–8 predate launch. Experiment groups in that period are future assignment cohorts, not exposed treatment.")
if not k['orders']: st.warning('No delivered orders match these filters.')
else:
    t1,t2,t3=st.tabs(['Performance','City & store drill-down','Experiment & bonus'])
    with t1:
        l,r=st.columns(2)
        with l:
            st.subheader("Weekly delivered orders")
            w=pd.DataFrame(v['weeks']).set_index('week')
            st.bar_chart(w['orders'],color='#32C5AC')
        with r:
            st.subheader("Contribution per order by week (INR)")
            st.line_chart(w['cm_per_order'],color='#D97706')
        st.subheader("Orders by IST hour")
        h=pd.DataFrame(v['hours']).set_index('hour').reindex(range(24),fill_value=0)
        st.bar_chart(h['orders'],color='#32C5AC')
    with t2:
        st.subheader("City performance")
        st.dataframe(pd.DataFrame(v['cities']),hide_index=True,use_container_width=True)
        st.subheader("Store detail")
        stores=pd.DataFrame(v['stores'])
        drill=st.selectbox("Drill down to city",['All visible cities']+sorted(stores.city.unique()))
        if drill!='All visible cities':stores=stores[stores.city.eq(drill)]
        st.dataframe(stores,hide_index=True,use_container_width=True)
        st.download_button('Export filtered store metrics',stores.to_csv(index=False),'store_metrics.csv','text/csv')
    with t3:
        st.caption('Experiment readout is the full launch period, all cities, night orders. Dashboard filters above do not alter this analysis.')
        st.dataframe(pd.read_csv(ROOT/'results/experiment_metrics.csv'),hide_index=True,use_container_width=True)
        st.subheader('Weekly treatment lift (%)')
        st.line_chart(pd.read_csv(ROOT/'results/weekly_experiment.csv').set_index('week')['lift_pct'])
        st.subheader('Four-week night demand forecast')
        st.dataframe(pd.read_csv(ROOT/'results/forecast.csv'),hide_index=True,use_container_width=True)
        st.subheader('Ask the data (12 verified business questions)')
        ans=pd.read_csv(ROOT/'results/answer_table.csv')
        q=st.selectbox('Choose a verified question',ans.question)
        row=ans[ans.question.eq(q)].iloc[0]
        st.write(row.answer);st.code(row.sql,language='sql')
with st.expander("Metric definitions"):
    st.markdown("""- **Night:** 00:00–03:59:59 IST; launch: September 28, 2026.
- **AOV:** gross GMV / delivered orders. **Repeat:** customers with 2+ delivered orders in the selected filter / customers with at least one.
- **CM:** 22% × (GMV − discount) + delivery fee − rider cost − packaging − allocated night store cost. The complete 896-store-night calendar costs ₹2,060,800; no idle store-nights were observed.
- **Net GMV:** gross GMV minus linked refunds, attributed to original order.
- **Experiment group:** assignment, not promotion redemption. Empty filters display no rate rather than 0%.""")
