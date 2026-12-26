"""Clean (pandas), verify (DuckDB SQL), analyse the experiment, write outputs."""
import json, re
from pathlib import Path
import duckdb, numpy as np, pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep
ROOT=Path(__file__).resolve().parents[1]; RAW=ROOT/'data/raw'; OUT=ROOT/'outputs'
read=lambda f:pd.read_csv(RAW/f)
o=pd.read_csv(RAW/'orders.csv'); stores=read('stores.csv'); assign=read('experiment_assignment.csv')
rider=read('cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
cost=json.loads((RAW/'cost_sheet.json').read_text(encoding='utf-8'))
GM,PACK,NIGHT=cost['gross_margin_on_goods'],cost['packaging_cost_per_order'],cost['night_store_cost_per_store_per_night_inr']
LAUNCH=pd.Timestamp('2026-09-28')

# 1. normalise, THEN dedup
utc=o.source_system.eq('legacy_pos')
o['ist']=pd.to_datetime(o.created_at.str.replace('T',' ').str.rstrip('Z'))+pd.to_timedelta(utc*330,unit='m')
names={'bombay':'Mumbai','mumbai':'Mumbai','bangalore':'Bengaluru','blr':'Bengaluru','bengaluru':'Bengaluru','gurgaon':'Gurugram','gurugram':'Gurugram','hyd':'Hyderabad','hyderabad':'Hyderabad'}
spellings=o.city.value_counts()
o['city']=o.city.str.strip().str.lower().map(names); assert o.city.notna().all()
keys=['customer_id','store_id','rider_id','city','ist','status','gmv','discount','delivery_fee','promised_minutes','delivered_minutes','is_test']
conflicts=int((o.drop_duplicates(['order_id']+keys).order_id.duplicated()).sum())
assert conflicts==0, f'{conflicts} duplicate ids disagree after normalising: inspect before deduplicating'
d=o.sort_values(['order_id','source_system']).drop_duplicates('order_id')
ref=d[d.status.eq('REFUNDED')&~d.is_test]
refund=(-ref.gmv).groupby(ref.order_id.str.removesuffix('-R')).sum()
c=d[d.status.eq('DELIVERED')&~d.is_test].copy()
assert refund.index.isin(c.order_id).all()
c['refund']=c.order_id.map(refund).fillna(0)
h=c.ist.dt.hour
c['night']=h<4; c['post']=c.ist>=LAUNCH
c['week']=(c.ist.dt.normalize()-pd.Timestamp('2026-08-03')).dt.days//7+1
c['band']=pd.cut(h,[-1,3,9,15,21,23],labels=['00-04 Night','04-10','10-16','16-22','22-24']).astype(str)
c['on_time']=c.delivered_minutes<=c.promised_minutes
c['cm_var']=GM*(c.gmv-c.discount)+c.delivery_fee-h.map(rider)-PACK

# 2. store-night grid
ns=stores[stores.night_enabled]
grid=pd.MultiIndex.from_product([ns.store_id,pd.date_range(LAUNCH,'2026-11-22')],names=['store_id','date'])
p=c[c.post]; n=p[p.night]
cnt=n.groupby(['store_id',n.ist.dt.normalize().rename('date')]).size().reindex(grid,fill_value=0)
zero=int((cnt==0).sum()); assert len(grid)==896 and cnt.sum()==len(n)
cnt.rename('orders').reset_index().to_csv(OUT/'store_night_grid.csv',index=False)
key=pd.MultiIndex.from_arrays([c.store_id,c.ist.dt.normalize()])
c['store_cost']=np.where(c.night&c.post,NIGHT/cnt.reindex(key).to_numpy(),0.0); c['store_cost']=c.store_cost.fillna(0)
assert zero>0 or np.isclose(c.store_cost.sum(),NIGHT*len(grid))
c['cm']=c.cm_var-c.store_cost
c=c.merge(assign[['customer_id','experiment_group']],on='customer_id',how='left')
c[['order_id','customer_id','store_id','city','ist','week','band','night','post','gmv','discount','delivery_fee','refund','on_time','cm_var','store_cost','cm','experiment_group']].to_parquet(ROOT/'data/processed/orders.parquet',index=False)

# 3. pandas answers
p=c[c.post]; n=p[p.night]; g=p.groupby('night'); city_cost=ns.city.value_counts()*56*NIGHT
per=n.groupby('customer_id').size()
a=assign.assign(k=assign.customer_id.map(per).fillna(0))
m=a.groupby('experiment_group').k.mean(); C,F=m['control'],m['free_delivery']
pdx={1:[len(c)],2:(p.gmv-p.refund).groupby(p.city).sum().tolist(),3:[100*p.night.mean()],4:g.gmv.mean().tolist(),
 5:(100*g.on_time.mean()).tolist(),6:g.cm.mean().tolist(),7:((n.groupby('city').cm_var.sum()-city_cost)/n.groupby('city').size()).tolist(),
 8:[100*(per>=2).mean()],9:(100*g.refund.sum()/g.gmv.sum()).tolist(),10:[len(o)-len(d)],11:[int(utc.sum())],12:[C,F,100*(F/C-1)]}

# 4. independent DuckDB check, straight from raw CSVs
con=duckdb.connect()
for t,f in {'raw':'orders.csv','stores':'stores.csv','rider':'cost_rider_by_hour.csv','assign':'experiment_assignment.csv'}.items():
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv('{(RAW/f).as_posix()}',all_varchar=true,header=true)")
con.execute((ROOT/'sql/clean.sql').read_text(encoding='utf-8'))
assert con.execute('SELECT count(*),count(*) FILTER (n=0) FROM grid').fetchone()==(896,zero)
rows=[]; md=['# The 12 business answers','']
for block in re.split(r'(?m)^-- (?=Q)',(ROOT/'sql/questions.sql').read_text(encoding='utf-8'))[1:]:
    head,sql=block.split('\n',1); q,title,method=[x.strip() for x in head.split('|')]
    res=con.execute(sql).fetchall(); i=int(q[1:])
    nums=[float(v) for r in res for v in r if isinstance(v,(int,float)) and not isinstance(v,bool)]
    ok=len(nums)==len(pdx[i]) and np.allclose(sorted(nums),sorted(pdx[i]),rtol=1e-9)
    assert ok, f'{q} mismatch SQL={nums} pandas={pdx[i]}'
    lab={False:'Day',True:'Night'}
    text='; '.join(' '.join(lab[v] if isinstance(v,bool) else f'{v:,.2f}' if isinstance(v,float) else f'{v:,}' if isinstance(v,int) else v for v in r) for r in res)
    if i==12: text=f'control {res[0][0]:.4f}; free delivery {res[0][1]:.4f}; lift {res[0][2]:.2f}%'
    rows.append([q,title,text,method,'match'])
    md+=[f'## {q}. {title}',f'**Result:** {text}',f'**Method:** {method}',f'```sql\n{sql.strip()}\n```','']
pd.DataFrame(rows,columns=['q','question','result','method','pandas_vs_sql']).to_csv(OUT/'answers.csv',index=False)
(OUT/'answers.md').write_text('\n'.join(md+['Shared tables are built by `sql/clean.sql`.']),encoding='utf-8')

# 5. experiment
u=assign[['customer_id','experiment_group']].copy()
for name,s in {'night_orders':per,'night_cm':n.groupby('customer_id').cm_var.sum(),'all_orders':p.groupby('customer_id').size(),'all_cm':p.groupby('customer_id').cm_var.sum(),
  'pre_orders':c[~c.post].groupby('customer_id').size(),'aov':n.groupby('customer_id').gmv.mean()}.items():
    u[name]=u.customer_id.map(s)
u['converted']=u.night_orders.notna().astype(int)
u[['night_orders','night_cm','all_orders','all_cm','pre_orders']]=u[['night_orders','night_cm','all_orders','all_cm','pre_orders']].fillna(0)
T,K=u[u.experiment_group=='free_delivery'],u[u.experiment_group=='control']; ex=[]
for col,label in [('pre_orders','Pre-launch orders per user (balance)'),('night_orders','Night orders per user'),('aov','Night AOV, buyers (INR)'),('night_cm','Night variable margin per user (INR)'),('all_orders','All orders per user'),('all_cm','All-hours variable margin per user (INR)'),('converted','Night conversion')]:
    x,y=T[col].dropna(),K[col].dropna(); diff=x.mean()-y.mean()
    if col=='converted':
        pv=proportions_ztest([x.sum(),y.sum()],[len(x),len(y)])[1]; lo,hi=confint_proportions_2indep(x.sum(),len(x),y.sum(),len(y))
    else:
        pv=stats.ttest_ind(x,y,equal_var=False).pvalue; se=np.sqrt(x.var()/len(x)+y.var()/len(y)); lo,hi=diff-1.96*se,diff+1.96*se
    ex.append([label,y.mean(),x.mean(),diff,lo,hi,pv])
pd.DataFrame(ex,columns=['metric','control','free_delivery','difference','ci_low','ci_high','p_value']).to_csv(OUT/'experiment.csv',index=False)
size=u.experiment_group.value_counts()
w=n.groupby(['week','experiment_group']).size().unstack().div(size); w['lift_pct']=100*(w.free_delivery/w.control-1); w.to_csv(OUT/'weekly_lift.csv')

# 6. audit and headline numbers
audit=[['Raw rows',len(o),len(d),'Deduplicated on order_id after normalising time and city'],['City spellings',len(spellings),4,'Mapped to four cities'],
 ['UTC-stamped rows',int(utc.sum()),0,'legacy_pos + 5h30'],['Duplicate rows',len(o)-len(d),0,'Zero field conflicts after normalising'],
 ['Exact full-row duplicates',int(read('orders.csv').duplicated().sum()),0,'Subset of duplicates'],['Test rows',int(o.is_test.sum()),0,'Excluded'],
 ['Cancelled orders',int(d.status.eq('CANCELLED').sum()),0,'Excluded'],['Refund rows (unique)',len(ref),0,'Joined to original order'],
 ['Missing delivered_minutes',int(o.delivered_minutes.isna().sum()),int(p.on_time.size and c.order_id.map(d.set_index('order_id').delivered_minutes).isna().sum()),'Cancelled/refund rows; not imputed'],
 ['Missing promo_code',int(o.promo_code.isna().sum()),int(c.order_id.map(d.set_index('order_id').promo_code).isna().sum()),'Means no promo; kept blank'],['Delivered orders',len(o),len(c),'Analysis table']]
pd.DataFrame(audit,columns=['check','before','after','treatment']).to_csv(OUT/'data_quality.csv',index=False)
base=n.cm.sum()/len(n); v=n.cm_var.mean()
res=dict(night_orders=len(n),night_cm=base,day_cm=float(p[~p.night].cm.mean()),night_var=v,zero_store_nights=zero,grid=len(grid),
 orders_per_store_night=len(n)/896,breakeven=NIGHT/v,cm_refund_margin=base-GM*n.refund.sum()/len(n),cm_refund_full=base-n.refund.sum()/len(n),
 lift=100*(F/C-1),srm_p=float(stats.chisquare(size.values).pvalue),total_night_loss=float(n.cm.sum()))
(OUT/'results.json').write_text(json.dumps(res,indent=1))
p.groupby(['city','band']).agg(orders=('order_id','size'),net_revenue=('gmv',lambda s:(GM*(s-p.loc[s.index,'discount'])+p.loc[s.index,'delivery_fee']).sum()),margin=('cm','sum')).to_csv(OUT/'unit_economics.csv')
print('All 12 answers match (pandas vs DuckDB).'); print(json.dumps(res,indent=1))
