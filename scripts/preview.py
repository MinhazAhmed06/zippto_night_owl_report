"""Create an offline dashboard with aggregate data and no external resources."""
import csv
import json
from build import ROOT, OUT
with (OUT/'dashboard.csv').open(encoding='utf-8',newline='') as f:
    data=[{k:v if k in ['city','band','store_id','week','arm'] else float(v) for k,v in row.items()}
          for row in csv.DictReader(f)]
template=(ROOT/'web/preview.html').read_text(encoding='utf-8')
payload=json.dumps(data,separators=(',',':')).replace('<',r'\u003c')
(ROOT/'Dashboard.html').write_text(template.replace('__AGGREGATES__',payload),encoding='utf-8')
