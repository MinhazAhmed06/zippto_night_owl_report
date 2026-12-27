"""Typeset the Zippto v1.1 snapshot, memo and query appendix as vector PDFs."""
import csv
import json
import textwrap
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextToPath
from matplotlib.patches import Rectangle
from build import ROOT, OUT

plt.rcParams.update({'pdf.fonttype':42,'font.family':'DejaVu Sans','text.parse_math':False})
INK='#15333c'
TEAL='#006e62'
MUTED='#50666b'
RED='#af3e25'
SOFT='#e2f1ec'
LINE='#dce6e2'
PAPER='#fcfcf8'
W,H=595,842
X,R=40,555
WIDTH=R-X
DOC=ROOT/'report'
DOC.mkdir(exist_ok=True)
font=TextToPath()
pages=[]


def read(name):
    with (OUT/(name+'.csv')).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def rect(x,y,w,h,color):
    fig.add_artist(Rectangle((x/W,1-(y+h)/H),w/W,h/H,transform=fig.transFigure,
                             facecolor=color,edgecolor='none',zorder=-1))


def put(x,y,s,size=10,color=INK,bold=False,align='left',family='DejaVu Sans'):
    fig.text(x/W,1-y/H,str(s),ha=align,va='top',fontsize=size,color=color,
             fontweight='bold' if bold else 'normal',fontfamily=family)


def para(y,s,x=X,width=WIDTH,size=10.4,color=INK,step=None):
    prop=FontProperties(family='DejaVu Sans',size=size)
    line=''
    for word in s.split():
        new=(line+' '+word).strip()
        if font.get_text_width_height_descent(new,prop,False)[0]>width-1:
            put(x,y,line,size,color)
            y += step or size*1.48
            line=word
        else:
            line=new
    put(x,y,line,size,color)
    return y+(step or size*1.48)


def heading(y,s):
    put(X,y,s,13.5,INK,True)


def page(section,title,sub):
    global fig
    fig=plt.figure(figsize=(W/72,H/72),facecolor=PAPER)
    pages.append(fig)
    rect(0,0,W,7,TEAL)
    put(X,26,'ZIPPTO   /   NIGHT OWL',9,TEAL,True)
    put(R,26,section.upper(),9,MUTED,True,'right')
    rect(X,45,WIDTH,1,LINE)
    put(X,61,title,22,INK,True)
    para(99,sub,size=10.6,color=MUTED)
    rect(X,795,WIDTH,1,LINE)
    put(X,806,'INDIA AI OPEN    /    ZIPPTO  v1.1    /    28 SEP – 22 NOV 2026    /    IST',8,MUTED)
    put(R,805,f'{len(pages):02}',9,TEAL,True,'right')


def table(y,headers,rows,widths,step=24,size=9.3,left=1):
    assert sum(widths)==WIDTH
    for i,row in enumerate([headers]+rows):
        rect(X,y,WIDTH,step,INK if i==0 else ('#edf3ef' if i%2 else '#f7f8f4'))
        x=X
        for j,(label,w) in enumerate(zip(row,widths)):
            val=str(label)
            col='white' if i==0 else RED if val.startswith(('−','-₹')) else INK
            put(x+7 if j<left else x+w-7,y+(step-size)/2-1,val,size,col,i==0,
                'left' if j<left else 'right')
            x+=w
        y+=step
    return y


def note(y,title,body,height=79):
    rect(X,y,WIDTH,height,SOFT)
    rect(X,y,3,height,TEAL)
    put(X+13,y+11,title,10.6,TEAL,True)
    end=para(y+30,body,X+13,WIDTH-26,9.7)
    assert end<y+height+2,(title,end,y+height)


def val(x,d=2,symbol=''):
    x=float(x)
    return ('−' if x<0 else '')+symbol+f'{abs(x):,.{d}f}'


def memo():
    page('CFO decision memo','End the blanket night fee waiver',
         'Keep paid nights in Bengaluru. Test a smaller footprint elsewhere before committing to another rollout. Hold expansion until night contribution covers the operating schedule.')
    rect(X,149,WIDTH,83,INK)
    for x,n,label in [(55,'−₹6.32 lakh','NIGHT CONTRIBUTION'),(232,'+14.85%','ORDERS / USER LIFT'),(401,'−₹12.48','CM CHANGE / USER¹')]:
        put(x,164,n,18,'white',True)
        put(x,198,label,8.1,'#c3eae0',True)
    for y,n,t,p in [
        (259,'01','Night demand falls short of break-even',
         'Across 29,343 orders, each night delivery generated ₹48.71 after rider and packaging costs. The store charge averaged ₹70.23. At today’s mix, each store needs 47.2 orders a night to break even. It gets 32.7.'),
        (369,'02','The waiver buys frequency at a loss',
         'Free delivery raised orders per assigned customer by 14.85% but cut night contribution by ₹12.48 per assignee before store costs (95% CI −₹14.16 to −₹10.80). The evidence for more first-time night buyers is inconclusive.'),
        (479,'03','The early lift faded',
         'The order lift dropped from 31.9% in weeks 1–2 to 3.7% in weeks 7–8. Night buyers repeated often, yet their daytime orders were almost identical to other customers’. Eight weeks cannot establish a lasting habit.')]:
        put(X,y,n,14,TEAL,True)
        put(X+38,y,t,13,INK,True)
        para(y+25,p,X+38,WIDTH-38,10.35)
    note(588,'Next four weeks  /  keep the ₹25 fee',
         'Keep Bengaluru open and test fewer stores in Mumbai. Gurugram and Hyderabad account for 84% of the night loss. Consolidate there only if store costs are avoidable. Track total contribution and on-time service against comparable unchanged areas.',98)
    para(705,'Risk  /  Closing stores may lengthen trips or push orders into other hours. The experiment randomized a fee, so it cannot estimate the effect of withdrawing night service. Reverse consolidation if service deteriorates without a contribution gain.',size=9.5,color=MUTED)
    put(X,770,'¹ Difference in night contribution per assigned user, free minus control, before shared costs.',8.3,MUTED)


def audit():
    page('01   /   Data quality','340,249 rows yield 316,981 deliveries',
         'Treat the order ID as an event key. Preserve credits separately until the delivery they belong to has been identified. Raw issue counts overlap.')
    heading(148,'How the row count changes')
    rows=[]
    for r in read('waterfall'):
        rows.append([r['action'],val(r['before'],0),val(r['change'],0),val(r['after'],0)])
    table(174,['Step','Before','Change','After'],rows,[231,92,94,98])
    heading(342,'Normalize the inputs before removing copies')
    y=371
    for h,b in [
        ('Time','102,224 legacy POS rows carry Z. Add 330 minutes only to these. The other 238,025 app rows are already local. This changes the date on 10,423 raw rows, the time band on 17,710 and launch eligibility on 201.'),
        ('City','Use the store’s city. Thirteen labels become four and 102,359 rows change. BLR and Bangalore map to Bengaluru, Bombay to Mumbai, Gurgaon to Gurugram and Hyd to Hyderabad. Case and spaces explain the other variants.'),
        ('Copies','Raw DISTINCT removes only 1,133 rows. Normalizing time and city resolves 2,569 more. A unique event index rejects any residual conflicts. The 3,702 copies include 3,477 deliveries, 102 cancellations and 123 credits.'),
        ('Exclusions','Raw flags include 917 test rows and 8,793 cancellations. Deduplicate first, exclude 900 tests, then remove 8,661 remaining cancellations. Keep 143,255 pre-launch deliveries for balance and 173,726 after launch.'),
        ('Credits','10,128 raw refund events become 10,005 unique credits. Strip the terminal -R and link to the delivery. All match, including 66 full refunds. Of these credits, 4,303 cross bands, 33 cross launch and 36 post after 22 November.')]:
        put(X,y,h,10.2,TEAL,True)
        y=para(y,b,116,439,9.55)+14
    note(699,'Reconciliation',
         'All 17 validation checks pass. The non-test records match the customer and rider cities. The raw-to-clean count, source hashes, city labels and status breakdown are in outputs/.',78)


def econ():
    page('02   /   Unit economics','The store bill turns nights negative',
         'Use the cost sheet’s definition of net revenue. Each city has four night-enabled stores and pays ₹515,200 for 56 nights, regardless of order volume.')
    rows=read('economics')
    allrows=[r for r in rows if r['city']=='All']
    data=[]
    for key,label in [('gmv','Gross order value'),('discounts','Discount'),('fees','Delivery fee'),
                      ('revenue','Net revenue'),('rider','Rider'),('packaging','Packaging'),('store','Night store'),('contribution','Contribution')]:
        data.append([label]+[val(float(r[key])/int(r['orders']),2,'₹') for r in allrows])
    table(147,['Per delivered order','Night','Day'],data,[255,130,130],22)
    para(358,'Revenue = 22% × (GMV − discount) + fee. Subtract the local-hour rider rate, packaging and the store share. Sum unrounded amounts before dividing by deliveries.',size=9.6,color=MUTED)
    heading(406,'Night economics by city')
    day={r['city']:r['cm_per_order'] for r in rows if r['band']=='Day'}
    data=[[r['city'],val(r['orders'],0),val(r['variable_per_order']),val(r['store_per_order']),val(r['cm_per_order']),val(day[r['city']]),val(r['contribution'],0)] for r in rows if r['band']=='Night' and r['city']!='All']
    table(433,['City','Orders','Pre-store','Store','Night CM','Day CM¹','Total CM'],data,[87,61,78,64,77,67,81],23,8.65)
    para(562,'¹ Day CM per order is shown for comparison. All other columns cover nights. Amounts are INR per order except total CM. Split ₹2,300 across each store-night’s orders. All 896 had orders. Separate ledger entries handle empty nights.',size=10)
    note(633,'Refund sensitivity  /  why the accounting convention matters',
         'The supplied revenue formula uses gross GMV less discounts. Deduct refunds for net GMV and refund rates. If each refund also reverses 22% of credited value, night CM falls to −₹24.36 and day CM to ₹94.88 per order. The recommendation holds.',94)
    para(746,'See outputs/economics.csv for both bands by city and outputs/hourly.csv for each observed local hour. Contribution excludes costs absent from the supplied sheet.',size=8.9,color=MUTED)


def experiment():
    page('03   /   Randomized experiment','More orders, uncertain buyer growth',
         'The assignment is at customer level. Retain zero-order users. Compare 21,098 free-delivery assignees with 20,902 controls over the same eight weeks.')
    heading(147,'Free delivery minus control')
    ex=read('experiment')
    data=[]
    labels=['Orders / assigned','Conversion (%)','Orders / buyer','AOV (₹)','Variable CM / user (₹)','Allocated CM / user (₹)','Allocated CM / order (₹)']
    for idx,(label,r) in enumerate(zip(labels,ex)):
        d=3 if idx==0 else 2
        data.append([label,val(r['control'],d),val(r['free'],d),val(r['difference'],d),
                     f"{val(r['lower'],d)} to {val(r['upper'],d)}",
                     '<0.001' if float(r['p'])<.001 else val(r['p'],3)])
    table(175,['Night outcome','Control','Free','Change','95% CI for change','p'],data,[145,62,59,63,133,53],24,8.85)
    para(379,'Conversion is the share with a delivered night order. Its difference is in percentage points. Orders per buyer and AOV describe the orders and customers who selected into purchase. Their composition can change with the offer.',size=9.45,color=MUTED)
    heading(441,'The assignment checks are reassuring, with caveats')
    para(469,'Every customer has one assignment dated 28 September. The exact 50/50 split test gives p = 0.341 and the city balance test p = 0.492. Every free night order paid ₹0 and every control night order paid ₹25. All daytime deliveries paid ₹15.',size=10)
    para(529,'Prior activity differs by 1.05 percentage points (p = 0.002) and tenure by 2.95 days (p = 0.009). The largest absolute standardized difference is 0.031. Adjusting for city, tenure, pre-period orders, GMV and activity gives +0.0969 orders and −₹12.49 variable contribution per user.',size=10)
    note(610,'Why use contribution before store costs to evaluate the waiver?',
         'The same stores open for both groups. Allocating more of the bill to the busier arm changes its reported margin without increasing the bill. The waiver costs ₹12.48 per user in variable contribution. Allocated figures condition on the observed shares.',95)
    para(724,'Uncertainty uses one observation per assignee, two-sided normal tests and user-level ratio linearization. The 95% intervals are pointwise. Holm adjustment across 15 contrasts leaves both the order lift and variable night contribution effects significant. See outputs/experiment.csv.',size=9.3,color=MUTED)


def novelty():
    page('04   /   Persistence and spillover','The offer’s early advantage faded',
         'The full-period lift was 14.85% with a 95% interval from 10.09% to 19.83%. The last week was effectively flat. Individual weeks are noisy.')
    rows=read('weekly')
    ax=fig.add_axes([.146,.57,.754,.232],facecolor=PAPER)
    xx=list(range(1,9))
    y=[float(r['lift_pct']) for r in rows]
    ax.axhline(0,color=MUTED,lw=.8)
    ax.fill_between(xx,[float(r['lift_low']) for r in rows],[float(r['lift_high']) for r in rows],color='#cce8df')
    ax.plot(xx,y,color=TEAL,lw=2.2,marker='o',ms=5)
    ax.set_xticks(xx,[f'W{i}' for i in xx])
    ax.set_yticks([-10,0,10,20,30,40,50],[f'{i}%' for i in [-10,0,10,20,30,40,50]])
    ax.tick_params(colors=MUTED,length=0,labelsize=9,pad=6)
    ax.spines[:].set_visible(False)
    put(X,137,'Weekly lift in night orders per assigned user',11,TEAL,True)
    para(391,'Shading shows pointwise 95% intervals on the relative lift. Week 1 begins 28 September.',size=9,color=MUTED)
    heading(427,'Compare the change within each customer')
    para(454,'Weekly excess orders per assignee fell from 0.0252 in weeks 1–2 to 0.0030 in weeks 7–8. The change was −0.0222 (95% CI −0.0279 to −0.0165, p < 0.001). This is consistent with novelty. The timing comparison is exploratory and cannot tell us how long the decline will last.',size=10)
    heading(536,'Do night buyers order more during the day?')
    table(561,['Day orders per user','Night buyer','No night order','Gap','95% CI for gap'],
          [[r['period'],val(r['night_buyer'],3),val(r['never_night'],3),val(r['gap'],3),
             val(r['lower'],3)+' to '+val(r['upper'],3)] for r in read('day_association')],[131,84,98,60,142],21,9)
    para(660,'Night status is defined after launch. It reflects customer choice. The randomized waiver comparison gives +0.033 day orders per user (95% CI −0.026 to +0.091). Neither comparison establishes a daytime gain from opening nights.',size=10)
    para(728,'Across all hours, the waiver changed variable contribution by −₹7.47 per user (95% CI −₹13.77 to −₹1.16). This secondary result is uncertain after adjustment for multiple comparisons (Holm p = 0.122).',size=9.5,color=MUTED)


def future():
    page('05   /   Planning','Where could paid nights work?',
         'Project the control group’s mean night contribution per user to each city’s assigned population, then subtract the full eight-week store bill. Hold service coverage fixed.')
    data=[]
    for r in read('paid_scenario'):
        data.append([r['city'],val(r['expected_orders'],0),val(r['contribution'],0,'₹'),
                     val(r['lower'],0,'₹')+' to '+val(r['upper'],0,'₹')])
    table(150,['Paid-only scenario','Orders','Eight-week CM','Approx. 95% range'],data,[132,75,117,191],25,9.2)
    para(292,'Bengaluru looks viable at the regular fee. Mumbai is close enough to test. The two smaller markets still lose money at four stores each. These ranges describe control-sample uncertainty only. They exclude rerouting, changes in capacity, competitive response and any future demand shift.',size=10.1)
    heading(377,'Four-week planning forecast')
    f=read('forecast')
    table(406,['Week starting','Current offer mix','Stress range','All paid'],[[r['week_start'],
          val(r['status_quo'],0),val(r['stress_low'],0)+' – '+val(r['stress_high'],0),val(r['paid_scenario'],0)] for r in f],[140,132,134,109],23)
    para(538,'Plan for 14,152 night deliveries from 23 November to 20 December at the current footprint. The paid scenario scales the latest control order rate to all 42,000 users. The week-eight offer effect was close to zero, so both projections are similar.',size=10)
    para(602,'At the ends of weeks 4 to 7, predict all remaining weeks through week 8. Across ten overlapping forecasts, the last observed week had the lowest average absolute error at 45 orders. Two-week, four-week and expanding averages missed by 67, 123 and 166 respectively.',size=10)
    note(688,'Use this as a staffing baseline',
         'The stress range adds and subtracts the largest backtest miss of 99 orders. It is not a prediction interval. Only one four-week holdout exists. Reforecast weekly, especially after changing stores or fees.',90)


def service():
    page('06   /   Service and operating hours','Higher on-time rates hide slower trips',
         'Every night order has a 15-minute promise. The day promise is ten minutes. Compare the same clock before making a staffing decision.')
    rows=read('service')
    table(150,['Band','Promise','Mean delivery','On time','Within 10 min'],
          [[r['band'],r['promise']+' min',r['mean_minutes']+' min',r['on_time_pct']+'%',r['within_ten_pct']+'%'] for r in rows],
          [85,89,122,94,125],26)
    para(248,'Night deliveries take 3.39 minutes longer on average. Only 28.35% meet a ten-minute benchmark. A pilot that reroutes orders should measure delivery minutes and cancellations alongside compliance with the advertised promise.',size=10.3)
    heading(329,'Would closing at 02:00 save money?')
    para(357,'The first two hours account for 21,077 of 29,343 night orders. The remaining 8,266 still contribute ₹405,396 before store costs. The sheet specifies a flat nightly cost. Removing two hours saves money only if avoidable costs or retained sales justify it.',size=10.1)
    data=[[r['city'],val(r['early'],0),val(r['late'],0),val(r['savings_needed'],2,'₹')] for r in read('shorter_hours')]
    table(435,['City','00:00–02:00','02:00–04:00','Break-even savings¹'],data,[119,109,108,179],24)
    para(572,'¹ Per store-night, assuming the current offer mix and no displaced orders return at a different time. Divide the variable contribution from 02:00 to 04:00 by 224 scheduled store-nights per city. Recalculate after a fee change.',size=9.2,color=MUTED)
    note(647,'A practical test before changing coverage',
         'Confirm which store costs can actually be avoided. Rotate comparable service areas between current coverage and consolidation on matched weekdays, holding the fee constant. Compare total contribution per area, including lost demand, and track the share within ten minutes. Monitor spillover into neighbouring areas.',121)


def judgment():
    page('07   /   AI judgment and review','What was checked, and what changed',
         'AI assisted with source profiling, SQL, experiment design, independent checks, dashboard implementation and the report draft. The calculations are reproducible from the supplied files.')
    heading(151,'An actual mistake in the first experiment output')
    para(181,'The analysis script automatically computed a relative lift for every pair of positive means. It reported a 545.94% lift for the change in daytime orders. The control group changed by only 0.0072 orders per user. Dividing by that tiny change made a small, noisy difference look enormous.')
    note(264,'Correction',
         'Compare changes in absolute units. The free group rose by 0.0464 and control by 0.0072 daytime orders per user. The difference was +0.0392 (95% CI −0.0109 to +0.0893). The corrected script suppresses a percentage lift on this change.',97)
    heading(389,'Three checks that can catch a plausible wrong answer')
    y=423
    for i,h,b in [
        ('1','Read the raw timestamps twice','The SQL uses the source flag and Z suffix. A second implementation parses timezone-aware datetimes from the CSVs. Its Decimal-based money calculation also reproduces every answer at the reported precision.'),
        ('2','Create a night without orders','The real file has no empty store-night. Count-driven allocation would accidentally pass. A fixture with one delivery and 111 empty store-nights checks that the ledger charges all 112 store-nights.'),
        ('3','Test repeats under filters','Repeat rates cannot be averaged across weeks. The dashboard counts buyers again for every slice. Separate SQL aggregations match all 2,349 slices, including the store drill-down.')]:
        put(X,y,i,12,TEAL,True)
        put(X+25,y,h,11,INK,True)
        y=para(y+21,b,X+25,WIDTH-25,9.7)+20
    para(728,'The two implementations were both AI-assisted. Agreement checks the arithmetic under shared assumptions. It does not establish that the assumptions are correct. The supplied cost note and the stated launch definition are the final references.',size=9.25,color=MUTED)


def answers():
    rows=read('answers')
    def answer(row):
        q=int(row['question'])
        r=json.loads(row['answer'])
        if q==2:
            return '   /   '.join(f"{v['city_rank']}. {v['city']} ₹{v['net_gmv']:,.2f}" for v in r)
        if q==12:
            a=r[0]
            return f"Free {a['free_delivery']:.6f}   /   Control {a['control']:.6f}   /   Lift +{a['lift_pct']:.4f}%"
        if q in (4,5,6,9):
            return '   /   '.join(v['band']+' '+(val(list(v.values())[-1],2,'₹') if q in [4,6] else val(list(v.values())[-1],4)+'%') for v in r)
        a=r[0]
        if q==7:
            return a['city']+'   /   '+val(a['cm_per_order'],2,'₹')
        if q==8:
            return f"{a['repeat_pct']:.4f}%   /   {a['repeaters']:,} of {a['buyers']:,} night buyers"
        if q==3:
            return f"{a['night_pct']:.4f}%   /   {a['night_orders']:,} of {a['orders']:,} orders"
        return val(next(iter(a.values())),0)
    for i,chunk in enumerate([rows[:4],rows[4:8],rows[8:]]):
        page(f'Appendix   /   {i+1} of 3','Answer table  /  Q'+chunk[0]['question']+'–'+chunk[-1]['question'],
             'Run these SQLite queries on the tables created by scripts/build.py. Full precision inputs are retained through aggregation. The machine-readable version is outputs/answers.csv.')
        y=149
        for row in chunk:
            put(X,y,'Q'+row['question'],10.6,TEAL,True)
            put(X+39,y,row['metric'],9.65,INK,True)
            if row['question']=='02':
                for j,v in enumerate(json.loads(row['answer'])):
                    put(X+250*(j%2),y+20+17*(j//2),f"{v['city_rank']}. {v['city']} ₹{v['net_gmv']:,.2f}",10,TEAL)
                y+=60
            else:
                y=para(y+20,answer(row),size=10.2,color=TEAL)+7
            code=[]
            for line in row['sqlite_query'].splitlines():
                code+=textwrap.wrap(line,width=99,subsequent_indent='    ',break_long_words=False)
            height=len(code)*10.7+16
            rect(X,y,WIDTH,height,'#edf3ef')
            for j,line in enumerate(code):
                put(X+8,y+8+10.7*j,line,8.25,INK,family='DejaVu Sans Mono')
            y+=height+(35 if i<2 else 18)
        assert y<=806,y


if __name__=='__main__':
    assert read('answers')[0]['answer']=='[{"delivered_orders": 316981}]', 'Review snapshot narrative for new data.'
    memo()
    audit()
    econ()
    experiment()
    novelty()
    future()
    service()
    judgment()
    answers()
    for name,subset in [('Zippto_Night_Owl',pages),('CFO_memo',pages[:1]),('Answer_table',pages[-3:])]:
        with PdfPages(DOC/(name+'.pdf'),metadata={'Title':name.replace('_',' '),'Author':'Zippto | Analysis'}) as pdf:
            for p in subset:
                pdf.savefig(p)
    plt.close('all')
