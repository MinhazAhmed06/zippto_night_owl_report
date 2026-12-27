"""Independent source-to-answer check. No SQL for the 12 re-computations."""
import csv
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from build import DEFAULT, OUT, read_sql

IST = timezone(timedelta(hours=5,minutes=30))


def rows(path):
    with path.open(newline='',encoding='utf-8') as f:
        yield from csv.DictReader(f)


def verify(folder):
    assignments = {v['customer_id']:v['experiment_group'] for v in rows(folder/'experiment_assignment.csv')}
    stores = {v['store_id']:v for v in rows(folder/'stores.csv')}
    cost = json.loads((folder/'cost_sheet.json').read_text(),parse_float=Decimal)
    rider = {int(v['hour']):Decimal(v['rider_cost_per_order']) for v in rows(folder/'cost_rider_by_hour.csv')}
    hourly, cities, arms, buyers = defaultdict(Counter),defaultdict(Counter),Counter(),Counter()
    seen, orders, refunds = set(),{},{}
    utc = duplicates = clean = 0
    for v in rows(folder/'orders.csv'):
        oid = v['order_id']
        t = datetime.fromisoformat(v['created_at'].replace('Z','+00:00'))
        if t.tzinfo is not None:
            utc += 1
            t = t.astimezone(IST).replace(tzinfo=None)
        if oid in seen:
            duplicates += 1
            continue
        seen.add(oid)
        if v['is_test']=='True' or v['status']=='CANCELLED':
            continue
        if v['status']=='REFUNDED':
            refunds[oid.removesuffix('-R')] = -Decimal(v['gmv'])
            continue
        clean += 1
        if t<datetime(2026,9,28):
            continue
        city = stores[v['store_id']]['city']
        band = 'Night' if t.hour<4 else 'Day'
        if t.hour<4:
            buyers[v['customer_id']] += 1
            arms[assignments[v['customer_id']]] += 1
        gross = Decimal(v['gmv'])
        variable = (gross-Decimal(v['discount']))*cost['gross_margin_on_goods'] + Decimal(v['delivery_fee'])
        variable -= rider[t.hour]+cost['packaging_cost_per_order']
        orders[oid] = city,band
        hourly[band].update(n=1,gmv=gross,ontime=int(float(v['delivered_minutes'])<=int(v['promised_minutes'])),cm=variable)
        cities[city]['net'] += gross
        if t.hour<4:
            cities[city].update(n=1,cm=variable)
    for oid,refund in refunds.items():
        if oid in orders:
            city,band = orders[oid]
            cities[city]['net'] -= refund
            hourly[band]['refund'] += refund
    for s in stores.values():
        if s['night_enabled']=='True':
            fixed = 56*cost['night_store_cost_per_store_per_night_inr']
            cities[s['city']]['cm'] -= fixed
            hourly['Night']['cm'] -= fixed
    result = {int(r['question']):json.loads(r['answer']) for r in rows(OUT/'answers.csv')}
    assert clean==result[1][0]['delivered_orders']
    for i,city in enumerate(sorted(cities,key=lambda c:-cities[c]['net'])):
        assert result[2][i]==dict(city_rank=i+1,city=city,net_gmv=float(cities[city]['net']))
    assert result[3][0]['night_pct']==round(100*hourly['Night']['n']/len(orders),4)
    for i,band in enumerate(['Night','Day']):
        h=hourly[band]
        for q,key,val,digits in [(4,'aov',h['gmv']/h['n'],2),(5,'on_time_pct',100*h['ontime']/h['n'],4),
                                (6,'cm_per_order',h['cm']/h['n'],2),(9,'refund_pct',100*h['refund']/h['gmv'],4)]:
            assert result[q][i]['band']==band and result[q][i][key]==float(round(val,digits)), (q,band,val)
    worst = min(cities,key=lambda c:cities[c]['cm']/cities[c]['n'])
    assert result[7][0]==dict(city=worst,cm_per_order=float(round(cities[worst]['cm']/cities[worst]['n'],2)))
    assert result[8][0]['repeat_pct']==round(100*sum(n>1 for n in buyers.values())/len(buyers),4)
    assert result[10][0]['duplicates']==duplicates
    assert result[11][0]['utc_rows']==utc
    denominators = Counter(assignments.values())
    rates = {g:arms[g]/denominators[g] for g in arms}
    assert result[12][0]==dict(control=round(rates['control'],6),free_delivery=round(rates['free_delivery'],6),
                                lift_pct=round(100*(rates['free_delivery']/rates['control']-1),4))
    print('12/12 answers agree with a separate CSV, datetime and Decimal calculation.')


def test_empty():
    # Reuse the real economics SQL in a private in-memory test. Two enabled
    # stores, one order on one night, so 111 empty nights must still be paid.
    db=sqlite3.connect(':memory:')
    db.executescript("""
        CREATE TABLE stores(store_id,city,night_enabled);
        INSERT INTO stores VALUES ('a','Test','True'), ('b','Test','True'), ('c','Test','False');
        CREATE TABLE costs(goods_margin,pack,nightly);
        INSERT INTO costs VALUES (0.22,7,2300);
        CREATE TABLE rider_rates(hour,rider_cost_per_order);
        INSERT INTO rider_rates VALUES (0,58);
        CREATE TABLE post(store_id,city,customer_id,dt,week,hr,band,gmv,discount,fee,refund);
        INSERT INTO post VALUES ('a','Test','u','2026-09-28',1,0,'Night',500,0,25,0);
    """)
    db.executescript(read_sql('02_economics.sql'))
    assert db.execute('SELECT sum(n),sum(fixed_cost),sum(cm) FROM ledger').fetchone()==(1,112*2300,70-112*2300)
    print('Empty-night test passed with 111 empty store-nights.')
    db.close()


if __name__=='__main__':
    verify(DEFAULT if len(sys.argv)==1 else Path(sys.argv[1]))
    test_empty()
