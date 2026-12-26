from pathlib import Path
import pandas as pd, plotly.express as px, streamlit as st
from theme import CSS,COLORS,TEAL,EMERALD,inr,chart
ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title='Zippto Night Owl Intelligence',layout='wide'); st.markdown(CSS,unsafe_allow_html=True)
@st.cache_data
def read(path): return pd.read_csv(ROOT/path,encoding='utf-8')
try:
    cube,stores,repeat,exp,weekly,quality,answers=[read(p) for p in ['data/public/cube.csv','data/public/stores.csv','data/public/repeat.csv','outputs/experiment.csv','outputs/weekly_lift.csv','outputs/data_quality.csv','outputs/answers.csv']]
except FileNotFoundError as e:
    st.error(f'Missing data file: {e.filename}. Run `python src/export_public.py`.'); st.stop()
cube['period']=cube.band.str.contains('Night').map({True:'Night',False:'Day'})
SECTIONS=['Executive overview','Night vs day','City performance','Unit economics','Customer retention','Experiment analysis','Data quality and methodology']
sb=st.sidebar; sb.markdown('### Zippto Night Owl'); page=sb.radio('Section',SECTIONS)
st.title(page)
filtered=page in SECTIONS[:4]; since=True; cities=weeks=bands=groups=[]
if filtered or page==SECTIONS[4]: since=sb.toggle('Since launch only (28 Sep)',True)
if filtered:
    cities=sb.multiselect('City',sorted(cube.city.unique()),placeholder='All')
    weeks=sb.multiselect('Week',sorted(cube.week.unique()),placeholder='All')
    bands=sb.multiselect('Hour band',sorted(cube.band.unique()),placeholder='All')
    groups=sb.multiselect('Experiment group',sorted(cube.experiment_group.dropna().unique()),placeholder='All')
d=cube[cube.week>=9] if since else cube
for col,sel in [('city',cities),('week',weeks),('band',bands),('experiment_group',groups)]:
    if sel: d=d[d[col].isin(sel)]
if filtered and d.empty:
    st.info('No orders match these filters. Weeks 1–8 are before launch: turn off "Since launch only" or change the week.'); st.stop()
def summary(by):
    t=d.groupby(by,as_index=False)[['orders','gmv','refund','on_time','cm']].sum()
    return t.assign(net_gmv=t.gmv-t.refund,aov=t.gmv/t.orders,margin_per_order=t.cm/t.orders,on_time_pct=100*t.on_time/t.orders,refund_rate=100*t.refund/t.gmv)
def table(t):
    money=['net_gmv','aov','margin_per_order','cm']
    cfg={c:st.column_config.NumberColumn(c.replace('_',' ').capitalize()+' (₹)',format='%.2f') for c in money}
    st.dataframe(t.drop(columns=['gmv','refund','on_time'],errors='ignore'),hide_index=True,width='stretch',column_config=cfg)
def bar(t,x,y,title,label,money=False,**kw):
    kw.setdefault('color_discrete_sequence',[TEAL])
    chart(px.bar(t,x=x,y=y,color_discrete_map=COLORS,**kw),title,x=x.capitalize(),y=label,money=money)

if page==SECTIONS[0]:
    night=d[d.period=='Night']; k=st.columns(5)
    k[0].metric('Delivered orders',f'{d.orders.sum():,.0f}'); k[1].metric('Net GMV',inr(d.gmv.sum()-d.refund.sum()))
    k[2].metric('Night share',f'{100*night.orders.sum()/d.orders.sum():.2f}%')
    k[3].metric('Night margin per order',inr(night.cm.sum()/night.orders.sum()) if len(night) else 'n/a'); k[4].metric('Contribution margin',inr(d.cm.sum()))
    if not since: st.caption('Pre-launch orders carry no night store cost.')
    t=summary(['week','period'])
    for y,title,label,money in [('orders','Weekly delivered orders','Orders',False),('margin_per_order','Contribution margin per order','₹ per order',True)]:
        chart(px.line(t,x='week',y=y,color='period',color_discrete_map=COLORS,markers=True),title,'Week',label,money)
elif page==SECTIONS[1]:
    t=summary('period'); table(t); cols=st.columns(2)
    for i,(y,title,label,money) in enumerate([('aov','Average order value','₹',True),('on_time_pct','On-time delivery','%',False),('refund_rate','Refund rate','% of GMV',False),('margin_per_order','Margin per order','₹',True)]):
        with cols[i%2]: bar(t,'period',y,title,label,money,color='period')
elif page==SECTIONS[2]:
    bar(summary(['city','period']),'city','margin_per_order','Margin per order by city','₹ per order',True,color='period',barmode='group')
    table(summary('city').sort_values('net_gmv',ascending=False))
    st.subheader('Night margin by store')
    city=st.selectbox('City to drill into',sorted(d.city.unique()))
    x=stores[stores.city==city]; x=x[x.week.isin(weeks)] if weeks else x
    if x.empty: st.info('No night orders for this city in the selected weeks.')
    else:
        x=x.groupby('store',as_index=False)[['orders','cm']].sum().sort_values('cm')
        bar(x,'store','cm',f'{city}: night contribution since launch','₹',True,hover_data=['orders'])
        st.caption('Store names are anonymised. This drill-down follows the city and week filters only.')
elif page==SECTIONS[3]:
    t=summary('band'); bar(t,'band','margin_per_order','Margin per order by hour band','₹ per order',True); table(summary(['city','band']))
    st.caption('Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost. Refunds are reported separately.')
elif page==SECTIONS[4]:
    a,b=st.columns(2)
    city=a.selectbox('City',['All',*sorted(cube.city.unique())]); group=b.selectbox('Experiment group',['All',*sorted(cube.experiment_group.dropna().unique())])
    r=repeat[(repeat.since_launch==since)&(repeat.city==city)&(repeat.group==group)]
    if r.empty: st.info('No customers match this selection.')
    for col,p in zip(st.columns(2),['Night','Day']):
        x=r[r.period==p]
        if len(x):
            with col:
                st.metric(f'{p} repeat rate (2 or more orders)',f'{100*x[x.orders>=2].customers.sum()/x.customers.sum():.2f}%')
                bar(x.sort_values('orders'),'orders','customers',f'{p} orders per customer (8 = 8 or more)','Customers',color_discrete_sequence=[COLORS[p]])
    st.caption('Repeat rates count customers within the selection. Week and hour-band filters do not apply.')
elif page==SECTIONS[5]:
    st.caption('Full randomised sample since launch. Sidebar filters do not apply.')
    e=exp.set_index('metric'); c=st.columns(3)
    c[0].metric('Night orders per user lift',f"{100*e.loc['Night orders per user','difference']/e.loc['Night orders per user','control']:.2f}%")
    c[1].metric('All-hours variable margin per user',inr(e.loc['All-hours variable margin per user (INR)','difference']),help='Free delivery minus control')
    c[2].metric('Final week lift',f'{weekly.lift_pct.iloc[-1]:.2f}%')
    st.dataframe(exp,hide_index=True,width='stretch')
    chart(px.line(weekly,x='week',y=['control','free_delivery'],color_discrete_map=COLORS,markers=True),'Night orders per assigned user','Week','Orders per user')
    bar(weekly,'week','lift_pct','Free delivery lift by week (novelty check)','Lift %',color_discrete_sequence=[EMERALD])
else:
    st.subheader('Data quality audit'); st.dataframe(quality,hide_index=True,width='stretch')
    st.subheader('The 12 business answers'); st.dataframe(answers,hide_index=True,width='stretch')
    st.subheader('Methodology')
    st.markdown((ROOT/'reports/methodology.md').read_text(encoding='utf-8').split('\n',1)[1].replace('## ','#### '))
