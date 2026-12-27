"""Check each exported slice directly against priced orders and exercise Streamlit."""
import sys
import sqlite3
from itertools import product
import math
from streamlit.testing.v1 import AppTest
from build import ROOT, DB
sys.path.insert(0,str(ROOT))
from metrics import load,select,ask,fmt,METRICS

cube=load()
with sqlite3.connect(DB) as db:
    for level,band,arm,week in product(range(3),range(2),range(2),range(2)):
        dims=['city','store_id','band','arm','week']
        fields=[k if included else "'All'" for k,included in zip(dims,[level>=1,level>=2,band,arm,week])]
        if arm:
            fields[3]='experiment_group'
        if week:
            fields[-1]='cast(week as text)'
        query=f"""WITH per_buyer AS (
            SELECT {','.join(fields)},customer_id,count(*) n,sum(gmv) g,sum(cm) m,sum(on_time) ot,
                sum(refund) ref FROM priced GROUP BY 1,2,3,4,5,6)
            SELECT *,sum(n),sum(g),sum(m),sum(ot),sum(ref),count(*),sum(n>=2)
            FROM per_buyer GROUP BY 1,2,3,4,5"""
        if not (level or band or arm or week):
            lookup=cube.set_index(dims)
            seen=set()
        for row in db.execute(query):
            key=row[:5]
            seen.add(key)
            got=lookup.loc[key]
            for col,value in zip(['orders','gmv','cm','on_time','refund','buyers','repeaters'],row[-7:]):
                assert math.isclose(got[col],value,abs_tol=.00001),(key,col,value)
assert len(seen)==len(cube)
print(len(seen),'slices validated.')
app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=20).run()
assert not app.exception
assert [m.value for m in app.metric]==['29,343','₹13,940,154.26','₹475.08','−₹21.52','85.72%','80.31%']
for selector,value in zip(app.selectbox[:4],['Mumbai','Day','3','control']):
    selector.set_value(value)
app.run()
assert not app.exception
row=select(cube,dict(city='Mumbai',band='Day',week='3',arm='control',store_id='All')).iloc[0]
assert [m.value for m in app.metric]==[fmt(m,row[m]) for m in METRICS[:6]]
app.selectbox[4].set_value('Orders').run()
assert not app.exception
q='Week 3 day AOV in Mumbai for control'
assert fmt('AOV',row.AOV) in ask(cube,q)
assert 'Hyderabad −₹52.14' in ask(cube,'Rank cities by night margin')
assert '14.85%' in ask(cube,'experiment lift')
assert '14,152' in ask(cube,'forecast')
app.chat_input[0].set_value(q).run()
assert not app.exception and fmt('AOV',row.AOV) in app.text[-1].value
print('Dashboard filters, chart metric, drill-down rendering and chat passed.')
