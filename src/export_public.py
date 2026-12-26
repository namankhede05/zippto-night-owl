"""Aggregate the order table into ID-free files for the public dashboard."""
from itertools import product
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'data/public'; OUT.mkdir(parents=True,exist_ok=True)
d=pd.read_parquet(ROOT/'data/processed/orders.parquet')
SUM=dict(orders=('order_id','size'),gmv=('gmv','sum'),refund=('refund','sum'),on_time=('on_time','sum'),cm=('cm','sum'))
d.groupby(['city','week','band','experiment_group'],as_index=False,dropna=False).agg(**SUM).to_csv(OUT/'cube.csv',index=False,encoding='utf-8')
s=d[d.night&d.post].groupby(['city','store_id','week'],as_index=False).agg(orders=('order_id','size'),cm=('cm','sum'))
label={x:f'Store {i+1:02d}' for i,x in enumerate(sorted(s.store_id.unique(),key=lambda x:s[s.store_id==x].cm.sum()))}
s.assign(store=s.store_id.map(label)).drop(columns='store_id').to_csv(OUT/'stores.csv',index=False,encoding='utf-8')
rows=[]
cities=['All',*sorted(d.city.unique())]; groups=['All',*sorted(d.experiment_group.dropna().unique())]
for since,city,group,night in product([True,False],cities,groups,[True,False]):
    x=d[(d.night==night)&(d.post|(not since))]
    if city!='All': x=x[x.city==city]
    if group!='All': x=x[x.experiment_group==group]
    n=x.groupby('customer_id').size().clip(upper=8).value_counts()
    rows+=[(since,city,group,'Night' if night else 'Day',int(k),int(v)) for k,v in n.items()]
pd.DataFrame(rows,columns=['since_launch','city','group','period','orders','customers']).to_csv(OUT/'repeat.csv',index=False,encoding='utf-8')
print('cube rows',len(d.groupby(['city','week','band','experiment_group'],dropna=False)),'smallest cell',d.groupby(['city','week','band','experiment_group'],dropna=False).size().min(),'store cell min',s.orders.min())
