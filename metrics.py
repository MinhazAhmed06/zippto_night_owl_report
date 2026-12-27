"""Shared dashboard calculations and bounded, local natural-language lookup."""
from pathlib import Path
import re
import pandas as pd

OUT=Path(__file__).resolve().parent/'outputs'
LABELS={'All':'All groups','free_delivery':'Free delivery','control':'Control'}
METRICS=['Orders','GMV','AOV','CM / order','Repeat','On time','Net GMV','Refund rate','Contribution']
CITIES=['Bengaluru','Gurugram','Hyderabad','Mumbai']


def load():
    d=pd.read_csv(OUT/'dashboard.csv',dtype={'week':str})
    d['Orders']=d.orders
    d['GMV']=d.gmv
    d['AOV']=d.gmv/d.orders
    d['CM / order']=d.cm/d.orders
    d['Repeat']=100*d.repeaters/d.buyers
    d['On time']=100*d.on_time/d.orders
    d['Net GMV']=d.gmv-d.refund
    d['Refund rate']=100*d.refund/d.gmv
    d['Contribution']=d.cm
    return d


def select(d,filters):
    view=d
    for k,v in filters.items():
        view=view[view[k].ne('All') if v=='detail' else view[k].eq(v)]
    return view


def fmt(key,value):
    if key=='Orders':
        return f'{value:,.0f}'
    if key in ['Repeat','On time','Refund rate']:
        return f'{value:.2f}%'
    return ('−' if value<0 else '') + f'₹{abs(value):,.2f}'


def ask(d,question):
    text=question.lower().replace('-',' ')
    if re.search(r'\b(forecast|projection)\b',text):
        f=pd.read_csv(OUT/'forecast.csv')
        return (f"Network forecast for 23 Nov–20 Dec with the same offer and footprint: "
                f"{int(f.status_quo.sum()):,} night orders. The last-week baseline gives "
                f"{int(f.status_quo.iloc[0]):,} per week. Only eight historical weeks are available.")
    if re.search(r'\b(lift|experiment|assigned)\b',text):
        e=pd.read_csv(OUT/'experiment.csv').set_index('metric')
        a=e.loc['Night orders / assigned']
        m=e.loc['Night variable CM / assigned']
        return (f"Full experiment · all cities and weeks. Free delivery produced {a.free:.4f} night orders "
                f"per assigned user versus {a.control:.4f} in control. Lift was {a.lift_pct:.2f}% "
                f"(95% CI {a.lift_low:.2f}% to {a.lift_high:.2f}%). Night contribution before fixed costs "
                f"changed by {fmt('Contribution',m.difference)} per assigned user.")
    rules={'Net GMV':r'net gmv','AOV':r'aov|average (order|basket)','On time':r'on time|punctual',
           'Repeat':r'repeat','Refund rate':r'refund','Contribution':r'total (contribution|margin|profit)',
           'CM / order':r'margin|profit|contribution|\bcm\b','GMV':r'gmv|gross value','Orders':r'orders?|volume'}
    key=next((k for k,v in rules.items() if re.search(v,text)),None)
    if not key:
        return 'Try one metric, such as “Rank cities by night margin” or “Week 3 day AOV in Mumbai for control”.'
    request={'city':CITIES,'band':['Night','Day'],'arm':['Free delivery','Control']}
    filters={'store_id':'All','week':'All'}
    for field,options in request.items():
        found=[v for v in options if re.search(r'\b'+v.lower()+r'\b',text)]
        if field=='arm' and 'free' in text and 'Free delivery' not in found:
            found.append('Free delivery')
        if len(found)>1:
            return 'Ask about one city, band and group at a time, or ask to rank cities.'
        filters[field]=found[0].lower().replace(' ','_') if found and field=='arm' else (found or ['All'])[0]
    weeks=re.findall(r'\b(?:week\s*|w)(\d+)\b',text)
    if weeks:
        if len(weeks)!=1 or weeks[0] not in list('12345678'):
            return 'Choose a single week from 1 to 8.'
        filters['week']=weeks[0]
    ranking=bool(re.search(r'\b(rank|cities|city|worst|best|highest|lowest)\b',text)) and filters['city']=='All'
    if ranking:
        filters['city']='detail'
    scope=' · '.join([filters['band']+' orders', 'Week '+filters['week'] if weeks else 'All weeks',LABELS[filters['arm']]])
    answer=select(d,filters).sort_values(key,ascending=False)
    values=', '.join((row.city if row.city!='All' else 'All cities')+' '+fmt(key,row[key]) for _,row in answer.iterrows())
    return f'{scope} · {key} — {values}.'
