import streamlit as st
BG,CARD,LINE,TEXT,MUTED='#0A1222','#111C33','#22304D','#E8EEF7','#93A4C0'
TEAL,EMERALD,SLATE='#2DD4BF','#10B981','#7C8DB0'
COLORS={'Night':TEAL,'Day':SLATE,'free_delivery':EMERALD,'control':SLATE}
CSS=f"""<style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html,body,.stApp,.stApp p,.stApp label,.stApp input,h1,h2,h3{{font-family:Inter,system-ui,sans-serif!important}}
.block-container{{max-width:1320px;padding-top:2.5rem}}h1{{font-size:1.75rem!important;font-weight:600!important}}h3{{font-size:1.05rem!important}}
[data-testid="stSidebar"]{{border-right:1px solid {LINE}}}
[data-testid="stMetric"]{{background:{CARD};border:1px solid {LINE};border-radius:8px;padding:14px 16px;transition:border-color .2s}}
[data-testid="stMetric"]:hover{{border-color:{TEAL}}}[data-testid="stMetricValue"]{{font-size:1.5rem;font-variant-numeric:tabular-nums}}</style>"""
def inr(v):
    for size,unit in ((1e7,' Cr'),(1e5,' L')):
        if abs(v)>=size: return f"{'−' if v<0 else ''}₹{abs(v)/size:,.2f}{unit}"
    return f"{'−' if v<0 else ''}₹{abs(v):,.2f}"
def chart(fig,title,x='',y='',money=False):
    fig.update_layout(title=title,paper_bgcolor=CARD,plot_bgcolor=CARD,font=dict(family='Inter',color=TEXT),margin=dict(l=16,r=16,t=64,b=16),
        legend=dict(orientation='h',y=1.02,x=1,xanchor='right',yanchor='bottom',title=''),height=360,hoverlabel=dict(bgcolor=BG))
    fig.update_xaxes(title=x,gridcolor=LINE); fig.update_yaxes(title=y,gridcolor=LINE,zerolinecolor=MUTED,tickprefix='₹' if money else '')
    st.plotly_chart(fig,width='stretch',theme=None)
