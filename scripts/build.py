"""Build all accounting and Q1-Q12 outputs with Python's SQLite library."""
import csv
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT, SQL, LOCAL = ROOT/'outputs', ROOT/'sql', ROOT/'local'
DEFAULT = ROOT.parent/'1797833337810-zippto_night_owl_v1.1'
DB = LOCAL/'zippto.sqlite'
FILES = dict(raw='orders', stores='stores', riders='riders', customers='customers',
             assignments='experiment_assignment', rider_rates='cost_rider_by_hour')


def save(name, headers, rows):
    with (OUT/name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


def read_sql(name):
    return (SQL/name).read_text(encoding='utf-8')


def ingest(db, folder):
    hashes = []
    for table, name in FILES.items():
        path = folder/(name+'.csv')
        with path.open(newline='', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            names = next(reader)
            assert all(re.fullmatch('[a-z_]+', n) for n in names)
            db.execute(f"CREATE TABLE {table} ("+', '.join(n+' TEXT' for n in names)+')')
            db.executemany(f"INSERT INTO {table} VALUES ("+','.join('?'*len(names))+')', reader)
        hashes.append([path.name, hashlib.sha256(path.read_bytes()).hexdigest()])
    for table, col in [('assignments','customer_id'),('customers','customer_id'),
                       ('riders','rider_id'),('stores','store_id'),('rider_rates','hour')]:
        db.execute(f'CREATE UNIQUE INDEX {table}_key ON {table}({col})')
    path = folder/'cost_sheet.json'
    costs = json.loads(path.read_text())
    hashes.append([path.name, hashlib.sha256(path.read_bytes()).hexdigest()])
    save('inputs.csv',['file','sha256'],hashes)
    db.execute('CREATE TABLE costs(goods_margin REAL,pack REAL,nightly REAL)')
    db.execute('INSERT INTO costs VALUES (?,?,?)', [costs[k] for k in (
        'gross_margin_on_goods','packaging_cost_per_order','night_store_cost_per_store_per_night_inr')])
    db.commit()


def validate(db):
    checks = {
        'Unparsed times or unknown stores': 'SELECT count(*) FROM staged WHERE placed_ist IS NULL OR canonical_city IS NULL',
        'City aliases mapping to multiple cities': 'SELECT count(*) FROM (SELECT city FROM staged GROUP BY 1 HAVING count(DISTINCT canonical_city)>1)',
        'Unrecognized flags or statuses': """SELECT count(*) FROM raw WHERE is_test NOT IN ('True','False')
            OR status NOT IN ('REFUNDED','DELIVERED','CANCELLED')""",
        'Missing or mismatched non-test dimensions': """SELECT count(*) FROM events e
            LEFT JOIN customers c USING(customer_id) LEFT JOIN riders r USING(rider_id)
            WHERE e.is_test='False' AND (e.city IS NOT c.city OR e.city IS NOT r.city)""",
        'Customers missing assignment or assigned late': """SELECT count(*) FROM customers c
            LEFT JOIN assignments a USING(customer_id) WHERE assigned_at IS NOT '2026-09-28'
            OR experiment_group NOT IN ('free_delivery','control') OR signup_date>assigned_at""",
        'Unknown assignees': 'SELECT count(*) FROM assignments LEFT JOIN customers USING(customer_id) WHERE city IS NULL',
        'Invalid delivered fields': """SELECT count(*) FROM events WHERE status='DELIVERED' AND is_test='False'
            AND (delivered_minutes='' OR promised_minutes='' OR gmv='' OR discount='' OR delivery_fee=''
            OR delivered_minutes+0<=0 OR promised_minutes+0<=0 OR discount+0<0 OR discount+0>=gmv+0 OR delivery_fee+0<0)""",
        'Bad refund suffix or sign': "SELECT count(*) FROM events WHERE status='REFUNDED' AND (substr(order_id,-2)<>'-R' OR gmv+0>=0)",
        'Unmatched refunds': """SELECT count(*) FROM refunds r LEFT JOIN delivered d ON r.parent_id=d.order_id
            WHERE r.customer_id IS NOT d.customer_id OR r.store_id IS NOT d.store_id OR r.refunded_at<d.placed_ist""",
        'Excess refunded': 'SELECT count(*) FROM delivered WHERE refund>gmv',
        'Unexpected delivery window': """SELECT count(*) FROM delivered WHERE dt NOT BETWEEN '2026-08-03' AND '2026-11-22'
            OR (band='Night' AND (night_enabled<>'True' OR dt<'2026-09-28'))""",
        'Missing prices or assignments': 'SELECT count(*) FROM priced WHERE cm IS NULL OR experiment_group IS NULL',
        'Delivery fee exceptions': """SELECT count(*) FROM priced WHERE fee<>CASE WHEN band='Day' THEN 15
            WHEN experiment_group='control' THEN 25 ELSE 0 END""",
        'Unaccounted deliveries': 'SELECT abs((SELECT count(*) FROM post)-(SELECT sum(n) FROM ledger))',
        'Missing store nights': "SELECT abs(count(*)-56*(SELECT count(*) FROM stores WHERE night_enabled='True')) FROM store_nights",
        'Missing fixed cost in paise': 'SELECT round(abs((SELECT sum(fixed_cost) FROM ledger)-(SELECT sum(fixed_cost) FROM store_nights))*100)',
        'Wrong refund total in paise': 'SELECT round(abs((SELECT sum(refund) FROM delivered)-(SELECT sum(refund) FROM refunds))*100)',
    }
    results = [(name,db.execute(q).fetchone()[0]) for name,q in checks.items()]
    save('checks.csv',['check','exceptions'],results)
    bad = [r for r in results if r[1]!=0]
    if bad:
        raise ValueError(bad)


def export(db):
    def query(q):
        cursor = db.execute(q)
        return [c[0] for c in cursor.description],cursor.fetchall()
    for name, q in {
        'service':read_sql('07_service.sql'),
        'shorter_hours':read_sql('08_hours.sql'),
        'audit':read_sql('04_audit.sql'),
        'economics':read_sql('05_economics_summary.sql'),
        'city_mapping':"""SELECT quote(city) raw_label,canonical_city,count(*) raw_rows
                          FROM staged GROUP BY 1,2 ORDER BY 2,1""",
        'status_audit':"""SELECT status,is_test,count(*) raw,count(DISTINCT order_id) unique_ids,
                          count(*)-count(DISTINCT order_id) extra FROM raw GROUP BY 1,2""",
        'store_nights':"""SELECT city,count(*) store_nights,sum(n=0) empty,min(n) minimum,max(n) maximum,
                          sum(n) orders,sum(fixed_cost) store_cost FROM store_nights GROUP BY 1""",
        'hourly':"""SELECT city,hr,band,count(*) orders,round(avg(gmv),2) aov,
                    round(avg(revenue),2) revenue_per_order,avg(rider) rider,avg(packaging) packaging,
                    round(avg(store_share),2) store_per_order,round(avg(cm),2) cm_per_order
                    FROM priced GROUP BY city,hr,band ORDER BY city,hr"""
    }.items():
        save(name+'.csv',*query(q))
    counts = dict(csv.reader((OUT/"audit.csv").read_text().splitlines()[1:]))
    waterfall, n = [], 0
    for label, change in [('Raw input','raw'),('Remove extra IDs','extra IDs'),
                          ('Exclude tests','unique test'),('Exclude cancelled','non-test cancelled'),
                          ('Separate refund events','unique refund')]:
        value = int(counts[change])
        before = n
        n += value if change=='raw' else -value
        waterfall.append((label,before,n-before,n))
    assert n == int(counts['clean deliveries'])
    save('waterfall.csv',['action','before','change','after'],waterfall)
    rows = []
    for ix,title,sql in re.findall(r'^-- Q(\d+) \| (.*?)\n(.*?;)',read_sql('03_answers.sql'),re.M|re.S):
        keys,values = query(sql)
        result = [dict(zip(keys,v)) for v in values]
        print(ix,result)
        rows.append([ix,title,json.dumps(result),sql])
    assert len(rows)==12
    save('answers.csv',['question','metric','answer','sqlite_query'],rows)


if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT
    LOCAL.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    temp = DB.with_suffix('.staging')
    temp.unlink(missing_ok=True)
    db = sqlite3.connect(temp)
    db.execute('PRAGMA temp_store=MEMORY')
    db.execute('PRAGMA cache_size=-130000')
    ingest(db,folder)
    for f in ['01_clean.sql','02_economics.sql']:
        db.executescript(read_sql(f))
    validate(db)
    export(db)
    db.close()
    temp.replace(DB)
