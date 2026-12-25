"""Render the executive report and one-page CFO memo from verified result tables."""
from pathlib import Path
from xml.sax.saxutils import escape
import math
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether
from reportlab.graphics.shapes import Drawing,Rect,String,Line
from reportlab.lib.units import mm
ROOT=Path(__file__).resolve().parents[1]; RES=ROOT/'results'; OUT=ROOT/'report'
NAVY=colors.HexColor('#173446'); TEAL=colors.HexColor('#087e77'); GRAY=colors.HexColor('#526b78'); LIGHT=colors.HexColor('#eff5f5'); RED=colors.HexColor('#b03b45')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='Kicker',fontName='Helvetica-Bold',fontSize=10,textColor=TEAL,spaceAfter=9))
styles.add(ParagraphStyle(name='Hero',fontName='Helvetica-Bold',fontSize=28,leading=31,textColor=NAVY,spaceAfter=12))
styles.add(ParagraphStyle(name='HeaderX',fontName='Helvetica-Bold',fontSize=20,leading=23,textColor=NAVY,spaceAfter=9))
styles.add(ParagraphStyle(name='SubX',fontName='Helvetica-Bold',fontSize=12,leading=15,textColor=TEAL,spaceBefore=10,spaceAfter=5))
styles.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=10.5,leading=15,textColor=NAVY,spaceAfter=8))
styles.add(ParagraphStyle(name='SmallX',fontName='Helvetica',fontSize=8.5,leading=11.5,textColor=GRAY,spaceAfter=5))
styles.add(ParagraphStyle(name='CellX',fontName='Helvetica',fontSize=9,leading=12,textColor=NAVY))
styles.add(ParagraphStyle(name='HeadCellX',fontName='Helvetica-Bold',fontSize=8.5,leading=11,textColor=colors.white))
styles.add(ParagraphStyle(name='SQLX',fontName='Courier',fontSize=8,leading=10,textColor=NAVY,wordWrap='LTR'))
W=A4[0]-80
def p(x,style='BodyX',raw=False):return Paragraph(str(x) if raw else escape(str(x)),styles[style])
def boldpara(x):return p(x,raw=True)
def table(rows,widths,sql=False):
    data=[]
    for i,row in enumerate(rows):
        data.append([p(v,'HeadCellX' if i==0 else ('SQLX' if sql and j==2 else 'CellX')) for j,v in enumerate(row)])
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,0),1,TEAL)]))
    return t
def heading(k,title,sub=None):
    a=[p(k,'Kicker'),p(title,'HeaderX')]
    if sub:a.append(p(sub,'SmallX'))
    return a
def money(x): return f'INR {x:,.2f}'
def n(x):return f'{x:,.0f}'
def draw_bars(e):
    d=Drawing(W,151); zero=310; scale=2.65
    d.add(Line(zero,12,zero,143,strokeColor=GRAY,strokeWidth=.6))
    for i,city in enumerate(['Bengaluru','Mumbai','Gurugram','Hyderabad']):
        row=e[(e.city==city)&(e.hour_band=='Night')].iloc[0]; val=row.cm_per_order;y=121-i*32
        d.add(String(0,y+4,city,fontName='Helvetica-Bold',fontSize=10,fillColor=NAVY))
        d.add(Rect(zero+val*scale if val<0 else zero,y,abs(val)*scale,15,fillColor=RED if val<0 else TEAL,strokeColor=None))
        d.add(String(zero+10,y+3,f'{val:,.2f}',fontName='Helvetica-Bold',fontSize=10,fillColor=RED if val<0 else TEAL))
    d.add(String(0,3,'Contribution margin per night order (INR); all cities negative.',fontName='Helvetica',fontSize=8,fillColor=GRAY));return d
def chart_lift(weekly):
    d=Drawing(W,150); left=44; bottom=22; top=130; xmax=W-17; scale=(top-bottom)/55
    def xx(i):return left+(xmax-left)*i/7
    def yy(v):return bottom+(v+10)*scale
    for tick in [-10,0,10,20,30,40]:
        y=yy(tick);d.add(Line(left,y,xmax,y,strokeColor=colors.HexColor('#dce6e8'),strokeWidth=.6));d.add(String(4,y-3,str(tick)+'%',fontName='Helvetica',fontSize=8,fillColor=GRAY))
    for i,row in weekly.iterrows():
        x=xx(i);y=yy(row.lift_pct)
        d.add(Line(x,yy(row.lift_ci_low),x,yy(row.lift_ci_high),strokeColor=TEAL,strokeWidth=1.4))
        if i:d.add(Line(xx(i-1),yy(weekly.iloc[i-1].lift_pct),x,y,strokeColor=TEAL,strokeWidth=2))
        d.add(Rect(x-3,y-3,6,6,fillColor=TEAL,strokeColor=None));d.add(String(x-7,3,f'W{int(row.week)}',fontSize=8,fillColor=GRAY))
    return d

def footer(canvas,doc):
    canvas.setStrokeColor(colors.HexColor('#dce6e8'));canvas.line(40,40,A4[0]-40,40)
    canvas.setFillColor(GRAY);canvas.setFont('Helvetica',8);canvas.drawString(40,26,'ZIPПTO NIGHT OWL  /  INDIA AI OPEN  /  DATA ANALYST'.replace('П','P'))
    canvas.drawRightString(A4[0]-40,26,str(doc.page))
def write_pdf(path,story):
    SimpleDocTemplate(str(path),pagesize=A4,leftMargin=40,rightMargin=40,topMargin=39,bottomMargin=54,title='Zippto Night Owl | Business Analysis',author='Luffaiar Mohammath').build(story,onFirstPage=footer,onLaterPages=footer)

def memo():
    return [p('CFO DECISION MEMO  |  24 DECEMBER 2026','Kicker'),p('Do not expand night delivery yet.','Hero'),
    p('Recommendation: stop blanket free delivery, pause or consolidate the weakest night-store coverage in Hyderabad and Gurugram, and retain a time-boxed paid-delivery pilot in Bengaluru. Test selective coverage in Mumbai only if store-level economics improve.','BodyX'),
    table([['Night order share','Night CM / order','Day CM / order'],['16.89%','INR -21.52','INR +97.17']],[W/3]*3),
    p('Three pieces of evidence','SubX'),
    boldpara('<b>1. Losses are structural.</b> 29,343 night orders generate INR 631,513 negative contribution after INR 2,060,800 of night store costs. At current variable margin (about INR 48.70/order), break-even needs ~42,308 orders in the same 56 nights (+44%).'),
    boldpara('<b>2. Geography matters.</b> Bengaluru is closest to break-even (INR -1.77/order); Mumbai -9.41, Gurugram -50.65 and Hyderabad -52.14. Every city is loss-making overnight on the supplied cost definition.'),
    boldpara('<b>3. Free delivery buys frequency, not durable economics.</b> Night orders per assigned user rise +14.85% (95% CI +10.09% to +19.83%), but variable contribution per assigned user falls INR 12.48. Weekly lift falls from 36.57% to -0.03%; conversion and AOV changes are not statistically clear.'),
    p('Operating plan and decision gates','SubX'),
    p('In the next four-week pilot: charge the normal night fee; test fewer enabled stores using matched catchments, monitor service levels and guardrail refunds. Require positive contribution including all store-nights and no material deterioration in on-time rate. Bengaluru needs roughly 3.6% more volume at current variable margin and capacity to break even; validate before expanding.'),
    p('Risks and unknowns','SubX'),
    p('Coverage reduction may change demand, SLA and rider availability. Free-delivery assignment has small baseline imbalances and likely novelty; pre-period adjustment supports the frequency finding but does not eliminate interference or external-validity risk. Refund-adjusted night margin is worse (INR -24.36/order). Costs are contribution, not full corporate profit.'),
    p('Source: organizer Zippto Night Owl v1.1; 16 weeks, 3 Aug-22 Nov 2026 IST; launch 28 Sep. All calculations are reproducible in the accompanying SQL and Python scripts.','SmallX')]
def run():
    OUT.mkdir(exist_ok=True)
    e=pd.read_csv(RES/'unit_economics.csv'); b=pd.read_csv(RES/'unit_economics_band.csv')
    ex=pd.read_csv(RES/'experiment_metrics.csv'); weekly=pd.read_csv(RES/'weekly_experiment.csv')
    a=pd.read_csv(RES/'answer_table.csv')
    story=memo()+[PageBreak()]
    story+=heading('01  /  DATA QUALITY','From 340,249 raw rows to 316,981 orders','Normalize before deduplication. Refund rows are value adjustments, not delivered orders.')
    story += [table([['Stage / issue','Affected rows','Fix and counts'],
      ['Raw data','340,249','13 raw city strings; 3 statuses; app + legacy_pos.'],
      ['City spelling','102,359','Map aliases/case/whitespace to store city; 4 canonical cities; zero unresolved.'],
      ['UTC versus IST','102,224 raw','All Z timestamps match legacy_pos; add +05:30. App timestamps already IST. All 340,249 normalized.'],
      ['Duplicate IDs','3,702','1,133 exact and 2,569 non-identical aliases/timestamps. Business fields agree after normalization. Prefer app representation; 336,547 remain.'],
      ['Test orders','917 raw; 900 unique','Remove is_test=true after dedup; 335,647 unique non-test rows remain.'],
      ['Cancelled orders','8,661','Exclude from delivered analysis.'],
      ['Refund rows','10,005','Remove from order count; strip -R from ID and link to parent. All linked, no orphan, no amount exceeds parent GMV.'],
      ['Delivered orders','316,981','Unique, non-test, delivered. No missing delivery minutes. 316,981 + 10,005 + 8,661 = 335,647.']],[111,85,W-196]),
      p('Boundary checks','SubX'),
      p('All delivered orders are within 3 Aug 00:00 to 23 Nov 00:00 IST (end exclusive). Night = hour 0,1,2,3; 04:00 is day. Launch starts 28 Sep 00:00 IST. Refunds are attributed to the original order city and timestamp, not the refund event timestamp; 36 refund events on 23 Nov are included for valid delivered parents.'),
      p('Data integrity','SubX'),
      p('Validated store-city, customer-to-assignment and rider keys; no conflicting canonical duplicate records, no orphan refunds, no pre-launch night orders. The 16 enabled stores x 56 nights calendar exists independently of orders. Raw UTC count is measured before cleaning, even for duplicate rows.'),
      p('Source files: orders.csv, customers.csv, stores.csv, riders.csv, experiment_assignment.csv, cost_sheet.json, cost_rider_by_hour.csv. Detailed audit: results/data_quality.csv and city_aliases.csv.','SmallX'),PageBreak()]
    story+=heading('02  /  UNIT ECONOMICS','Daytime profits subsidize night losses','Since launch | INR | gross-GMV cost-sheet convention')
    vals=[]
    for band in ['Night','Day']:
        x=b[b.hour_band==band].iloc[0];vals.append(x)
    rows=[['Component','Night','Day']]
    for col,label in [('orders','Delivered orders'),('gmv','Gross GMV'),('discounts','Discount'),('fees','Delivery fees'),('net_revenue','Net revenue (22% x (GMV - discount) + fee)'),('rider_cost','Less: rider cost'),('packaging_cost','Less: packaging'),('store_cost','Less: night store cost'),('total_cm','Total contribution'),('cm_per_order','Contribution per order'),('refund_adjusted_cm_per_order','CM / order after refund sensitivity')]:
        rows.append([label]+[n(x[col]) if col not in ['cm_per_order','refund_adjusted_cm_per_order'] else f'{x[col]:,.2f}' for x in vals])
    story += [table(rows,[W*.47,W*.265,W*.265]),Spacer(1,9),draw_bars(e),
      table([['City','Day CM/order','Night CM/order']]+[[city,f'{e[(e.city==city)&(e.hour_band=="Day")].iloc[0].cm_per_order:.2f}',f'{e[(e.city==city)&(e.hour_band=="Night")].iloc[0].cm_per_order:.2f}'] for city in ['Bengaluru','Mumbai','Gurugram','Hyderabad']],[W*.4,W*.3,W*.3]),Spacer(1,8),
      p('Store cost: 16 night-enabled stores x 56 nights x INR 2,300 = INR 2,060,800, charged even when idle. 896 observed store-nights have orders; zero empty nights. Each active store-night cost is spread across its orders. Any idle cost is separately added to city/hour-band totals in SQL.'),
      p('Primary margin follows the cost sheet: refunds are used for net GMV and refund rate. Sensitivity deducts 22% of refunded GMV from contribution (night INR -24.36; day INR 94.88). No assumption about refund processing cost or fee reversals. Rounding only at presentation.','SmallX'),
      PageBreak()]
    story+=heading('03  /  EXPERIMENT','Free delivery lifts orders, not margin','Intention-to-treat: all 42,000 assigned customers, including zero-order customers.')
    r=[['Metric','Control','Free delivery','Difference (95% CI)','p-value']]
    for i in range(7):
        x=ex.iloc[i]; isconv=i==0; k=100 if isconv else 1;dec=2 if i!=1 else 4
        value=lambda v:f'{v*k:.{dec}f}'
        lab=x.metric.replace(' (proportion)',' (%)').replace(' (INR)','')
        if isconv:lab+=' (pp diff)'
        pv=f'{x.p_value:.3g}' if x.p_value>0 else '<1e-300'
        r.append([lab,value(x.control),value(x.free_delivery),f'{value(x.difference)} [{value(x.ci_low)}, {value(x.ci_high)}]',pv])
    story += [table(r,[W*.35,W*.13,W*.14,W*.26,W*.12]),
      p('Randomisation and balance','SubX'),
      p('Control n=20,902; free delivery n=21,098. 50:50 sample ratio test p=0.339; home-city distribution p=0.492. Pre-launch orders/user p=0.826, but pre-launch active rate (+1.05 pp, p=0.0017) and signup age (-2.95 days, p=0.0088) differ. This is a caution, not proof of failed randomisation.'),
      p('Pre-treatment covariate-adjusted sensitivity (city, age, prior orders and prior activity): frequency effect +0.09695 [0.06730, 0.12659] orders/user; variable CM/user effect INR -12.49 [-14.17, -10.81]. Results remain similar.'),
      p('Novelty: weekly relative frequency lift','SubX'),chart_lift(weekly),
      p('Launch week +36.57%; week 16 -0.03%. Late (weeks 15-16) minus early (weeks 9-10) treatment effect = -0.02219 orders/user/week, 95% CI [-0.02789, -0.01650], p=2.35e-14. Novelty is consistent with the evidence; other time-varying effects are possible.','SmallX'),
      PageBreak()]
    story+=heading('04  /  METHODS & BONUS','What the evidence can and cannot establish')
    story += [p('Experiment method and caveats','SubX'),
      p('Conversion means at least one delivered night order per assigned user, not checkout conversion. Frequency = delivered night orders / assigned users. Welch tests and 95% intervals use user-level outcomes; ratio metrics (AOV and margin/order) use user-clustered delta-method intervals. Relative frequency lift uses a log-ratio interval. Weekly analyses are exploratory without multiplicity adjustment.'),
      p('Control night fees are INR 25 (13,589 orders); treatment night fees INR 0 (15,754). No exposure logs: assignment is the causal estimand. Conditional AOV and margin/order can reflect selection. Fully allocated fixed cost per order is endogenous to volume; variable margin per assigned user is a cleaner incremental measure. Interference, unequal exposure and chance baseline imbalance limit causal certainty.'),
      p('Bonus 1: do night users order more during the day?','SubX'),
      table([['Post-launch cohort','Users','Pre day/user','Post day/user','Change'],['Night user','8,968','3.454','3.439','-0.015'],['No night orders','33,032','3.399','3.437','+0.038']],[W*.34,W*.15,W*.17,W*.17,W*.17]),
      p('Daytime order frequency is almost identical after launch. Night users were slightly more active before launch; the descriptive cohort comparison is not causal.'),
      p('Bonus 2: four-week demand forecast','SubX'),
      table([['Week starting','Forecast','Approx. low','Approx. high']]+[[r.week_start,n(r.forecast_orders),n(r.approx_low),n(r.approx_high)] for _,r in pd.read_csv(RES/'forecast.csv').iterrows()],[W*.34,W*.22,W*.22,W*.22]),
      p('Only eight launch weeks exist. Four rolling-origin holdout weeks (13-16) compare last week (MAE 55), trailing 4-week mean (MAE 89.1), and trend (MAE 118.1). Last week wins; forecasts 3,538/week. Approximate ranges use rolling RMSE with t multiplier and sqrt(h) widening; not calibrated prediction intervals.','SmallX'),
      p('AI judgment / M7','SubX'),
      p('AI assisted with schema discovery, pipeline and SQL drafting, statistical methods and report layout. The exact-row-only dedup idea was wrong: it removed only 1,133 of 3,702 duplicate records. Verified via canonical ID checks, timestamp equivalence, refund reconciliation, cost-calendar reconciliation, and independently executed SQL. No answer-key access. The query picker is deterministic and does not fabricate answers.'),
      PageBreak()]
    # Full SQL in answer table, with every query copied from executed source.
    for start,end in [(0,4),(4,8),(8,12)]:
        story+=heading('05  /  ANSWER TABLE',f'Business questions {start+1}-{end}','Executed SQLite queries from sql/questions.sql. All source views are defined in sql/schema.sql; refund and cost fields are prepared by src/build_data.py.')
        rows=[['Question','Answer','Executed SQL']]
        for _,x in a.iloc[start:end].iterrows():
            rows.append([x.question,x.answer,x.sql.replace('\n',' ')])
        story.append(table(rows,[W*.24,W*.31,W*.45],sql=True))
        if end<12:story.append(PageBreak())
        else:
            story += [p('Reproduce the submission','SubX'),p('Extract the supplied dataset to data/raw and run python run_all.py. Open results/answers.md for the exact answer table; the per-question CSVs preserve numerical results. Launch dashboard with streamlit run app.py. dashboard.html is an offline interactive preview. The public GitHub link and Streamlit Cloud deployment must be created using the participant account.')]
    write_pdf(OUT/'Zippto_Night_Owl_Report.pdf',story)
    write_pdf(OUT/'CFO_Memo.pdf',memo())
if __name__=='__main__':run()
