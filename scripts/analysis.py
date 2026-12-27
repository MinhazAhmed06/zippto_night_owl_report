"""Assignment-level comparisons, novelty, day activity and forecast backtests."""
import sqlite3
from datetime import date, timedelta
import numpy as np
import pandas as pd
from scipy.stats import binomtest, chi2_contingency, norm

from build import OUT, DB, read_sql, save

Z = norm.ppf(.975)


def ratio_parts(x, y):
    # Linearize the ratio of totals. One influence value per assigned person.
    m = x.mean()/y.mean()
    influence = (x - m*y)/y.mean()
    return m, influence.var(ddof=1)/len(x)


def compare(metric, x, treated, y=None, scale=1):
    x, treated = np.asarray(x,dtype=float), np.asarray(treated,dtype=bool)
    y = np.ones(len(x)) if y is None else np.asarray(y,dtype=float)
    c, vc = ratio_parts(x[~treated], y[~treated])
    t, vt = ratio_parts(x[treated], y[treated])
    delta, se = t-c, np.sqrt(vc+vt)
    result = dict(metric=metric, control=c*scale, free=t*scale, difference=delta*scale,
                  lower=(delta-Z*se)*scale, upper=(delta+Z*se)*scale, p=max(1e-300,2*norm.sf(abs(delta/se))))
    if c>0 and t>0 and not str(metric).startswith('Change'):
        logse = np.sqrt(vt/t**2+vc/c**2)
        result.update(lift_pct=100*(t/c-1), lift_low=100*(t/c*np.exp(-Z*logse)-1),
                      lift_high=100*(t/c*np.exp(Z*logse)-1))
    return result


def export(name, records):
    pd.DataFrame(records).to_csv(OUT/(name+'.csv'), index=False, float_format='%.10g')


def analyse(db):
    u = pd.read_sql_query(read_sql('06_users.sql'),db)
    f = u.experiment_group.eq('free_delivery')
    n, buyers = u.nights, u.nights.gt(0)
    assert u.customer_id.is_unique and len(u)==42000
    assert n.sum()==db.execute("SELECT count(*) FROM priced WHERE band='Night'").fetchone()[0]
    balance = []
    for label,x in [('tenure_days',u.tenure),('pre_orders',u.pre_orders),('pre_gmv',u.pre_gmv),
                    ('pre_active',u.pre_orders>0),*[(v,u.city==v) for v in sorted(u.city.unique())]]:
        x = x.astype(float)
        rec = compare(label,x,f)
        rec['smd'] = rec['difference']/np.sqrt((x[f].var()+x[~f].var())/2)
        balance.append(rec)
    export('balance',balance)
    # Lin-style sensitivity check for chance imbalances. Include interactions
    # with centered pre-assignment covariates and use HC2 standard errors.
    cov = pd.concat([u[['tenure','pre_orders','pre_gmv']],u.pre_orders.gt(0).rename('active'),
                     pd.get_dummies(u.city,drop_first=True)],axis=1).astype(float)
    cov = (cov-cov.mean())/cov.std()
    design = np.column_stack([np.ones(len(u)),f,cov,cov.mul(f,axis=0)])
    inverse = np.linalg.inv(design.T @ design)
    hat = np.sum((design @ inverse)*design,axis=1)
    influence = design @ inverse[:,1]
    adjusted = []
    for metric,y in [('Night orders',n),('Conversion',buyers),('Variable night CM',u.night_variable)]:
        beta = inverse @ (design.T @ y.to_numpy(dtype=float))
        error = y.to_numpy(dtype=float) - design @ beta
        se = np.sqrt(np.sum((influence*error)**2/(1-hat)))
        adjusted.append(dict(metric=metric,difference=beta[1],lower=beta[1]-Z*se,upper=beta[1]+Z*se,
                             p=2*norm.sf(abs(beta[1]/se))))
    export('adjusted',adjusted)
    save('randomization.csv',['control','free','srm_binomial_p','city_chi2_p','max_abs_smd'],
        [[sum(~f),sum(f),binomtest(int(f.sum()),len(u),.5).pvalue,
          chi2_contingency(pd.crosstab(u.city,f))[1],max(abs(v['smd']) for v in balance)]])
    results = [
        compare('Night orders / assigned',n,f),
        compare('Night conversion (%)',buyers,f,scale=100),
        compare('Night orders / buyer',n,f,buyers),
        compare('Night AOV',u.night_gmv,f,n),
        compare('Night variable CM / assigned',u.night_variable,f),
        compare('Night allocated CM / assigned',u.night_cm,f),
        compare('Night allocated CM / order',u.night_cm,f,n),
        compare('Night variable CM / order',u.night_variable,f,n),
        compare('Night repeat among buyers (%)',n>=2,f,buyers,100),
        compare('Day orders / assigned',u.day_orders,f),
        compare('Change in day orders / assigned',u.day_orders-u.pre_orders,f),
        compare('All hours variable CM / assigned',u.total_variable,f),
        compare('Weekly nights, W1-2',u.early/2,f),
        compare('Weekly nights, W7-8',u.late/2,f),
        compare('Late minus early weekly nights',(u.late-u.early)/2,f),
    ]
    # Holm step-down adjustment for the full displayed family of contrasts.
    idx = np.argsort([v['p'] for v in results])
    prev = 0
    for i,j in enumerate(idx):
        prev = max(prev,min(1,(len(idx)-i)*results[j]['p']))
        results[j]['holm_p'] = prev
    export('experiment',results)
    by_week = pd.read_sql_query("""SELECT customer_id,week,count(*) n FROM priced
        WHERE band='Night' GROUP BY 1,2""",db).pivot(index='customer_id',columns='week',values='n')
    by_week = by_week.reindex(index=u.customer_id,columns=range(1,9)).fillna(0).to_numpy()
    assert np.all(by_week.sum(axis=1)==n.to_numpy())
    weeks = []
    for i,x in enumerate(by_week.T,1):
        row = compare(i,x,f)
        row.update(week_start=date(2026,9,28)+timedelta(weeks=i-1),
                   control_n=int(x[~f].sum()),free_n=int(x[f].sum()),orders=int(x.sum()))
        weeks.append(row)
    export('weekly',weeks)
    assoc = []
    for label,x in [('Before',u.pre_orders),('After',u.day_orders),('Change',u.day_orders-u.pre_orders)]:
        rec = compare(label,x,buyers)
        assoc.append(dict(period=label,never_night=rec['control'],night_buyer=rec['free'],
                          gap=rec['difference'],lower=rec['lower'],upper=rec['upper']))
    export('day_association',assoc)
    # Policy scenario, standardize observed control user outcomes to each entire city.
    # Uncertainty is conditional on the observed operating schedule and cost rates.
    policies = []
    for city in sorted(u.city.unique()):
        pop = u[u.city==city]
        control = pop[pop.experiment_group=='control']
        cost = db.execute('SELECT sum(fixed_cost) FROM store_nights WHERE city=?',(city,)).fetchone()[0]
        projected = len(pop)*control.night_variable.mean()-cost
        se = len(pop)*control.night_variable.std()/np.sqrt(len(control))
        policies.append(dict(city=city,users=len(pop),control_users=len(control),fixed=cost,
                             expected_orders=len(pop)*control.nights.mean(),contribution=projected,
                             lower=projected-Z*se,upper=projected+Z*se))
    export('paid_scenario',policies)
    forecast(weeks,len(u)/sum(~f))


def forecast(weeks, expansion):
    # Only 8 post-launch observations. Compare small, fixed rules at common origins.
    y = np.array([w['orders'] for w in weeks])
    control = np.array([w['control_n'] for w in weeks])
    methods = {'Last week':lambda v:v[-1], 'Last two':lambda v:v[-2:].mean(),
               'Last four':lambda v:v[-4:].mean(), 'All observed':lambda v:v.mean()}
    tests = []
    for end in range(4,8):
        for name,rule in methods.items():
            for horizon,actual in enumerate(y[end:],1):
                prediction = rule(y[:end])
                tests.append(dict(method=name,origin=end,horizon=horizon,prediction=prediction,
                                  actual=actual,absolute_error=abs(actual-prediction)))
    export('backtests',tests)
    scores = []
    for name in methods:
        rows = [v for v in tests if v['method']==name]
        scores.append(dict(method=name,mae=np.mean([r['absolute_error'] for r in rows]),
                           wape=100*sum(r['absolute_error'] for r in rows)/sum(r['actual'] for r in rows),
                           one_step_mae=np.mean([r['absolute_error'] for r in rows if r['horizon']==1])))
    export('forecast_scores',scores)
    best = min(scores,key=lambda v:v['mae'])['method']
    level = methods[best](y)
    errors = [v['absolute_error'] for v in tests if v['method']==best]
    export('forecast',[dict(week_start=date(2026,11,23)+timedelta(weeks=k),rule=best,
          status_quo=round(level),stress_low=round(level-max(errors)),stress_high=round(level+max(errors)),
          paid_scenario=round(methods[best](control)*expansion)) for k in range(4)])


if __name__=='__main__':
    with sqlite3.connect(DB) as db:
        analyse(db)
