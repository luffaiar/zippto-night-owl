"""Intention-to-treat analysis with assigned-user denominators and user-clustered CIs."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from scipy import stats
ROOT=Path(__file__).resolve().parents[1]; RESULT=ROOT/'results'
T,C='free_delivery','control'

def welch(x,y):
    x,y=np.asarray(x,dtype=float),np.asarray(y,dtype=float)
    diff=x.mean()-y.mean(); v1=x.var(ddof=1)/len(x);v2=y.var(ddof=1)/len(y)
    se=np.sqrt(v1+v2)
    if se==0: return diff,diff,diff,(1. if diff==0 else 0.)
    df=(v1+v2)**2/(v1*v1/(len(x)-1)+v2*v2/(len(y)-1))
    crit=stats.t.ppf(.975,df)
    return diff,diff-crit*se,diff+crit*se,2*stats.t.sf(abs(diff/se),df)

def compare(users,metric,col):
    x=users.loc[users.experiment_group.eq(T),col];y=users.loc[users.experiment_group.eq(C),col]
    diff,lo,hi,p=welch(x,y)
    return [metric,y.mean(),x.mean(),diff,lo,hi,p]

def ratio(users,metric,num,den='n'):
    # Ratio of group sums. User-level influence functions keep repeat orders clustered.
    vals=[]; var=[]
    for g in (C,T):
        a=users[users.experiment_group.eq(g)]
        r=a[num].sum()/a[den].sum()
        influence=(a[num]-r*a[den])/a[den].mean()
        vals.append(r);var.append(influence.var(ddof=1)/len(a))
    diff=vals[1]-vals[0]; se=np.sqrt(sum(var))
    p = 2*stats.norm.sf(abs(diff/se)) if se else (1. if diff==0 else 0.)
    return [metric,*vals,diff,diff-1.96*se,diff+1.96*se,p]

def build_users(a,o):
    ag=o.groupby('customer_id').agg(n=('order_id','size'),gmv=('gmv','sum'),cm=('allocated_cm','sum'),var_cm=('variable_margin','sum'),fees=('delivery_fee','sum'))
    u=a.merge(ag,how='left',on='customer_id')
    for c in ['n','gmv','cm','var_cm','fees']:u[c]=u[c].fillna(0)
    u['conversion']=u.n.gt(0).astype(int)
    return u

def log_lift_ci(u):
    x=u.loc[u.experiment_group.eq(T),'n']; y=u.loc[u.experiment_group.eq(C),'n']
    r=x.mean()/y.mean()
    se=np.sqrt(x.var(ddof=1)/(len(x)*x.mean()**2)+y.var(ddof=1)/(len(y)*y.mean()**2))
    lo,hi=np.exp(np.log(r)+np.array([-1,1])*1.96*se)
    return (r-1)*100,(lo-1)*100,(hi-1)*100

def run():
    with sqlite3.connect(ROOT/'data/zippto.sqlite') as con:
        a=pd.read_sql_query('SELECT * FROM assignments',con)
        o=pd.read_sql_query('SELECT * FROM orders',con)
        sn=pd.read_sql_query('SELECT * FROM store_nights',con)
    n=o[o.since_launch.eq(1)&o.hour_band.eq('Night')]
    u=build_users(a,n)
    # All store-nights contain orders in v1.1. If a future version has empty
    # nights, do not falsely attribute idle shared fixed costs to treatment.
    assert np.isclose(sn.empty_cost.sum(),0),'Report shared unallocated idle costs separately'
    names=['metric','control','free_delivery','difference','ci_low','ci_high','p_value']
    rows=[compare(u,'Night conversion (proportion)','conversion'),
          compare(u,'Night orders per assigned user','n'),
          ratio(u,'Gross AOV (INR)','gmv'),
          ratio(u,'Fully allocated CM per night order (INR)','cm'),
          compare(u,'Fully allocated CM per assigned user (INR)','cm'),
          compare(u,'Variable CM per assigned user (INR)','var_cm'),
          ratio(u,'Variable CM per night order (INR)','var_cm'),
          ratio(u,'Delivery fee per night order (INR)','fees')]
    pd.DataFrame(rows,columns=names).to_csv(RESULT/'experiment_metrics.csv',index=False)
    counts=a.experiment_group.value_counts()
    citytab=pd.crosstab(a.city,a.experiment_group); citytab.to_csv(RESULT/'assignment_city_balance.csv')
    srm=stats.chisquare([counts[C],counts[T]])
    citytest=stats.chi2_contingency(citytab)
    pre=build_users(a,o[o.since_launch.eq(0)])
    pre['signup_age']=(pd.Timestamp('2026-09-28')-pd.to_datetime(pre.signup_date)).dt.days
    random=pd.DataFrame([
        ['Sample ratio mismatch (50:50)',counts[C],counts[T],counts[T]-counts[C],np.nan,np.nan,srm.pvalue],
        ['Home-city distribution chi-square',citytest.statistic,citytest.dof,np.nan,np.nan,np.nan,citytest.pvalue],
        compare(pre,'Pre-launch delivered orders/user','n'),
        compare(pre,'Pre-launch active user rate','conversion'),
        compare(pre,'Signup age at launch (days)','signup_age'),
    ],columns=names);random.to_csv(RESULT/'randomization.csv',index=False)
    # Sensitivity to chance imbalances: pre-treatment adjustment, HC1 standard errors.
    cov=pre[['customer_id','n','conversion','signup_age']].rename(columns={'n':'pre_n','conversion':'pre_active'})
    adj=u.merge(cov,on='customer_id',validate='one_to_one')
    X=np.column_stack([np.ones(len(adj)),adj.experiment_group.eq(T).astype(float),
                       adj.pre_n,adj.pre_active,adj.signup_age,
                       pd.get_dummies(adj.city,drop_first=True,dtype=float)])
    inv=np.linalg.inv(X.T@X); ar=[]
    for target in ['n','conversion','var_cm']:
        y=adj[target].to_numpy(); b=inv@X.T@y; resid=y-X@b
        V=inv@(X.T@(X*resid[:,None]**2))@inv*len(y)/(len(y)-X.shape[1])
        se=np.sqrt(V[1,1]); ar.append([target,b[1],b[1]-1.96*se,b[1]+1.96*se,2*stats.norm.sf(abs(b[1]/se))])
    pd.DataFrame(ar,columns=['metric','adjusted_difference','ci_low','ci_high','p_value']).to_csv(RESULT/'adjusted_sensitivity.csv',index=False)
    wl=[]
    for week in range(9,17):
        g=build_users(a,n[n.week.eq(week)])
        r=compare(g,'Night orders/user','n')
        lift,lo,hi=log_lift_ci(g)
        wl.append([week,*r[1:],lift,lo,hi])
    pd.DataFrame(wl,columns=['week','control','free_delivery','difference','ci_low','ci_high','p_value','lift_pct','lift_ci_low','lift_ci_high']).to_csv(RESULT/'weekly_experiment.csv',index=False)
    early=build_users(a,n[n.week.isin([9,10])]);late=build_users(a,n[n.week.isin([15,16])])
    early['change']=late.n.to_numpy()/2-early.n.to_numpy()/2
    novelty=compare(early,'Late minus early treatment effect (weekly orders/user)','change')
    lift,lo,hi=log_lift_ci(u)
    pd.DataFrame([['Overall relative lift (%)',lift,lo,hi],['Novelty effect: late minus early (orders/user/week)',novelty[3],novelty[4],novelty[5]]],columns=['metric','estimate','ci_low','ci_high']).to_csv(RESULT/'experiment_lift_novelty.csv',index=False)
    pd.DataFrame([novelty],columns=names).to_csv(RESULT/'novelty_test.csv',index=False)
    # Descriptive treatment delivery-fee compliance; assignment is not redemption.
    pd.crosstab(n.experiment_group,n.delivery_fee).to_csv(RESULT/'fee_compliance.csv')
    print(pd.DataFrame(rows,columns=names).to_string(index=False));print(random.to_string(index=False)); print('lift',lift,lo,hi,'novelty',novelty)

if __name__=='__main__':run()
