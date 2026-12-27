"""Export only aggregates. Calculate unique and repeat buyers at each filter level."""
import sqlite3
from itertools import product
import pandas as pd
from build import DB, OUT

def build_cube():
    with sqlite3.connect(DB) as db:
        df = pd.read_sql_query("""SELECT city,store_id,band,week,experiment_group AS arm,customer_id,
            gmv,refund,discount,fee,revenue,packaging,rider,store_share,cm,on_time FROM priced""",db)
        assert db.execute("SELECT count(*) FROM store_nights WHERE n=0").fetchone()[0]==0, (
            'Empty nights require a separate unallocated cost line in the dashboard.')
    dims = ['city','store_id','band','week','arm']
    df['total'] = 'All'
    measures = ['gmv','refund','discount','fee','revenue','packaging','rider','store_share','cm','on_time']
    blocks = []
    for level,band,week,group in product(range(3),range(2),range(2),range(2)):
        by = ['total']+dims[:level]+[k for k,active in zip(dims[2:],[band,week,group]) if active]
        base = df.groupby(by,sort=False)
        block = base[measures].sum()
        block['orders'] = base.size()
        counts = df.groupby(by+['customer_id'],sort=False).size()
        block['buyers'] = counts.groupby(level=by).size()
        block['repeaters'] = counts.ge(2).groupby(level=by).sum()
        block = block.reset_index().drop(columns='total')
        for k in set(dims)-set(by):
            block[k] = 'All'
        blocks.append(block)
    cube = pd.concat(blocks,ignore_index=True).sort_values(dims)
    assert not cube.duplicated(dims).any()
    assert (cube.repeaters<=cube.buyers).all() and (cube.buyers<=cube.orders).all()
    assert abs((cube.revenue-cube.rider-cube.packaging-cube.store_share-cube.cm)).max()<.00001
    cube.to_csv(OUT/'dashboard.csv',index=False,float_format='%.8f')
    print(len(cube),'aggregate rows. Minimum cell size:',cube.orders.min())

if __name__=='__main__':
    build_cube()
