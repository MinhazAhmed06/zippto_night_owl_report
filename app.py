"""Streamlit entry point. Uses small aggregate files and no external APIs."""
from datetime import date,timedelta
from pathlib import Path
import pandas as pd
import streamlit as st
import altair as alt
from metrics import select,load,fmt,ask,LABELS,CITIES,METRICS

st.set_page_config(page_title='Zippto | Night Owl',layout='wide')
d=load()
TEAL,INK,RED='#00776C','#153641','#B34229'
WEEKS={str(i+1):f"W{i+1} · {(date(2026,9,28)+timedelta(weeks=i)):%d %b}" for i in range(8)}
WEEKS={'All':'All 8 weeks',**WEEKS}
st.markdown('**ZIPPTO &nbsp; / &nbsp; OPERATIONS** &nbsp;  ·  &nbsp; 28 SEP – 22 NOV 2026 &nbsp; / &nbsp; IST')
st.title('Night Owl')
reports=Path(__file__).resolve().parent/'report'
with st.expander('Decision, fee experiment and downloadable reports'):
    st.caption('Full study · all cities and weeks · independent of the operations filters below')
    st.write('**End the blanket waiver and test paid coverage city by city.** '
             'The randomized fee waiver increased night orders per assigned user by 14.85% '
             '(95% CI 10.09% to 19.83%). It reduced contribution before store costs by '
             '₹12.48 per assigned user (95% CI −₹14.16 to −₹10.80).')
    st.image(str(reports/'decision.png'),width='stretch')
    st.write('The experiment included all 42,000 assigned customers, including those with no orders. '
             'Conversion changed by +0.35 percentage points (95% CI −0.43 to +1.14). '
             'The experiment tests the fee. Closing stores requires a separate pilot.')
    for col,(label,filename) in zip(st.columns(3),[
        ('Full report','Zippto_Night_Owl.pdf'),('CFO memo','CFO_memo.pdf'),
        ('12 answers + SQL','Answer_table.pdf')]):
        col.download_button(label,(reports/filename).read_bytes(),filename,'application/pdf',width='stretch')

st.caption('Delivered orders only  ·  Week starts Monday  ·  Night runs from midnight until 04:00 IST  ·  All amounts in INR')
c=st.columns([1,1,1.1,1.2])
city=c[0].selectbox('City',['All']+CITIES)
band=c[1].selectbox('Hour band',['Night','Day','All'])
week=c[2].selectbox('Launch week',list(WEEKS),format_func=WEEKS.get)
arm=c[3].selectbox('Experiment group',list(LABELS),format_func=LABELS.get)
filters=dict(city=city,store_id='All',week=week,arm=arm,band=band)
r=select(d,filters).iloc[0]

for cols,keys in [(st.columns(3),METRICS[:3]),(st.columns(3),METRICS[3:6])]:
    for col,k in zip(cols,keys):
        col.metric(k,fmt(k,r[k]),border=True)
st.caption(f"{int(r.repeaters):,} repeat buyers out of {int(r.buyers):,} buyers in this selection. "
           f"Net GMV {fmt('Net GMV',r['Net GMV'])}  ·  Refunded {fmt('Refund rate',r['Refund rate'])} of GMV.")
if band=='Night':
    before=(r.cm+r.store_share)/r.orders
    st.info(f"Each night delivery contributed **{fmt('AOV',before)}** before store costs. "
            f"The allocated store cost was **{fmt('AOV',r.store_share/r.orders)}** per delivery. "
            f"Total contribution in this selection was **{fmt('AOV',r.cm)}**.")
if arm!='All':
    st.caption('This view includes deliveries only. Use the fee experiment above for outcomes per assigned user.')
st.caption('On-time targets differ by band. The night promise was 15 minutes and the day promise was 10 minutes.')
st.divider()
key=st.selectbox('Compare by',METRICS,index=3)
a,b=st.columns([1.35,1])
with a:
    st.subheader('Weekly trend')
    trend=select(d,{**filters,'week':'detail'}).copy()
    trend['Week']=trend.week.map(WEEKS)
    trend['Selected']=trend.week.eq(week)| (week=='All')
    trend['Value']=trend[key].map(lambda x:fmt(key,x))
    bars=alt.Chart(trend).mark_bar(cornerRadius=3,size=28).encode(
        x=alt.X('Week:N',axis=alt.Axis(labelAngle=-35),title=None),
        y=alt.Y(key+':Q',title=key),tooltip=['Week','Value'],
        opacity=alt.condition('datum.Selected',alt.value(1),alt.value(.32)),
        color=alt.condition(alt.datum[key]<0,alt.value(RED),alt.value(TEAL)))
    st.altair_chart(bars.properties(height=235),width='stretch')
    st.caption('The trend keeps all eight weeks in view. The selected week is highlighted.')
with b:
    st.subheader('Contribution per order')
    lines=[('GMV',r.gmv),('Discounts',-r.discount),('Goods margin at 22%',r.revenue-r.fee),
           ('Delivery fees',r.fee),('Rider',-r.rider),('Packaging',-r.packaging),
           ('Night store',-r.store_share),('Contribution',r.cm)]
    st.dataframe(pd.DataFrame([{'Line item':k,'Per order':fmt('AOV',v/r.orders)} for k,v in lines]),
                 hide_index=True,width='stretch')
    st.caption('Goods margin is 22% of discounted GMV. Store cost is shared within each store-night.')

def table(view,level):
    frame=view[[level]+METRICS].copy()
    frame.rename(columns={'city':'City','store_id':'Store','week':'Week'},inplace=True)
    for metric in METRICS:
        frame[metric]=frame[metric].map(lambda v:fmt(metric,v))
    st.dataframe(frame,hide_index=True,width='stretch')

st.subheader('City and store detail')
if city=='All':
    table(select(d,{**filters,'city':'detail'}).sort_values(key,ascending=False),'city')
drill=st.selectbox('Explore stores in',CITIES if city=='All' else [city])
stores=select(d,{**filters,'city':drill,'store_id':'detail'}).sort_values(key,ascending=False)
table(stores,'store_id')
with st.expander('View one store across all weeks'):
    store=st.selectbox('Store',stores.store_id.tolist())
    table(select(d,{**filters,'city':drill,'store_id':store,'week':'detail'}),'week')
st.download_button('Download this selection',select(d,filters).to_csv(index=False),'zippto_selection.csv','text/csv')
with st.expander('How to read these numbers'):
    st.write('Repeat is the share of buyers with at least two deliveries inside the selected slice. '
             'Each total counts buyers afresh. On time includes deliveries at the exact promise. '
             'Net GMV deducts refunds from the original order. The revenue formula follows the cost sheet. '
             'The group filter shows allocated accounting costs. To evaluate the waiver use the randomized '
             'comparison per assigned customer, including those who placed zero orders.')
st.divider()
st.subheader('Ask the data')
st.caption('Local lookup uses the words in your question, independently of the filters. Ask about one metric, '
           'city, band, group and week, or type “experiment lift” or “forecast” for the full network.')
for speaker,body in st.session_state.get('history',[]):
    with st.chat_message(speaker):
        st.text(body)
if question:=st.chat_input('Rank cities by night margin, or show week 3 AOV in Mumbai'):
    reply=ask(d,question)
    st.session_state.history=st.session_state.get('history',[])[-8:]+[('user',question),('assistant',reply)]
    st.rerun()
