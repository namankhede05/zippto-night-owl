import pandas as pd, numpy as np
from streamlit.testing.v1 import AppTest
P='data/public/'
def app(): return AppTest.from_file('../dashboard/app.py',default_timeout=90).run()
def test_cube_reproduces_answers():
    c=pd.read_csv(P+'cube.csv'); p=c[c.week>=9]; g=p.groupby(p.band.str.contains('Night'))[['orders','gmv','refund','on_time','cm']].sum()
    assert c.orders.sum()==316981
    assert np.allclose(g.cm/g.orders,[97.17427785,-21.52177452])
    assert np.allclose(g.gmv/g.orders,[575.30,475.08],atol=.005)
    assert np.allclose(100*g.on_time/g.orders,[66.58,80.31],atol=.005)
    assert np.allclose(100*g.refund/g.gmv,[1.81,2.72],atol=.005)
    r=pd.read_csv(P+'repeat.csv').query("since_launch and city=='All' and group=='All' and period=='Night'")
    assert round(100*r[r.orders>=2].customers.sum()/r.customers.sum(),2)==85.72
def test_public_files_have_no_ids():
    for f in ['cube','stores','repeat']:
        assert not {'order_id','customer_id','store_id'}&set(pd.read_csv(P+f+'.csv').columns)
def test_every_section_and_filter():
    at=app()
    for page in at.sidebar.radio[0].options:
        at.sidebar.radio[0].set_value(page).run(); assert not at.exception,page
    at=app()
    for m,v in zip(at.sidebar.multiselect,['Mumbai',10,'00-04 Night','control']):
        m.set_value([v]).run(); assert not at.exception and at.metric
    assert at.metric[2].value=='100.00%'
def test_empty_state():
    at=app(); at.sidebar.multiselect[1].set_value([1]).run(); assert at.info and not at.exception
