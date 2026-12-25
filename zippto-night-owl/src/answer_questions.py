"""Execute the actual answer-table SQL using built-in SQLite."""
from pathlib import Path
import sqlite3,re,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def run():
    text=(ROOT/'sql/questions.sql').read_text()
    parts=re.split(r'^-- Q(\d+) \| (.+)$',text,flags=re.M)
    rows=[]; outputs={}
    with sqlite3.connect(ROOT/'data/zippto.sqlite') as con:
        for i in range(1,len(parts),3):
            q,title,query=parts[i:i+3]; query=query.strip()
            df=pd.read_sql_query(query,con)
            df.to_csv(ROOT/f'results/q{q}.csv',index=False)
            outputs[q]=df.to_dict('records')
            answer='; '.join(', '.join(f'{k}={v:,.6g}' if isinstance(v,float) else f'{k}={v}' for k,v in row.items() if pd.notna(v)) for row in outputs[q])
            # Use string formatting without rounding away rupees or large GMV.
            answer='; '.join(', '.join(f'{k}={v:,.2f}' if isinstance(v,float) and abs(v)>=1000 else f'{k}={v}' for k,v in row.items() if pd.notna(v)) for row in outputs[q])
            rows.append({'question':f'Q{q} {title}','answer':answer,'sql':query})
        pd.read_sql_query('SELECT *, total_cm/NULLIF(orders,0) AS cm_per_order, (total_cm-0.22*refunds)/NULLIF(orders,0) AS refund_adjusted_cm_per_order FROM city_band_economics ORDER BY city,hour_band',con).to_csv(ROOT/'results/unit_economics.csv',index=False)
        pd.read_sql_query('SELECT hour_band,SUM(orders) AS orders,SUM(gmv) AS gmv,SUM(discounts) AS discounts,SUM(fees) AS fees,SUM(refunds) AS refunds,SUM(net_revenue) AS net_revenue,SUM(rider_cost) AS rider_cost,SUM(packaging_cost) AS packaging_cost,SUM(store_cost) AS store_cost,SUM(total_cm) AS total_cm,SUM(total_cm)/SUM(orders) AS cm_per_order,(SUM(total_cm)-0.22*SUM(refunds))/SUM(orders) AS refund_adjusted_cm_per_order FROM city_band_economics GROUP BY hour_band',con).to_csv(ROOT/'results/unit_economics_band.csv',index=False)
    pd.DataFrame(rows).to_csv(ROOT/'results/answer_table.csv',index=False)
    with open(ROOT/'results/answers.md','w') as f:
        f.write('# Answer table: all 12 business questions\n\nSQL dialect: SQLite; run build_data.py and answer_questions.py first. Values in INR unless stated.\n\n| Question | Answer | Executed SQL |\n|---|---|---|\n')
        for row in rows:
            f.write('| '+row['question']+' | '+row['answer']+' | `'+re.sub(r'\s+',' ',row['sql']).replace('|','\\|')+'` |\n')
    print(pd.DataFrame(rows)[['question','answer']].to_string(index=False))
if __name__=='__main__':run()
