import pandas as pd
from streamlit.testing.v1 import AppTest
def test_answers_match():
    a=pd.read_csv('outputs/answers.csv'); assert len(a)==12 and (a.pandas_vs_sql=='match').all()
def test_grid():
    import os, pytest
    if not os.path.exists('outputs/store_night_grid.csv'): pytest.skip('local-only file')
    assert len(pd.read_csv('outputs/store_night_grid.csv'))==896
def test_dashboard_runs():
    assert not AppTest.from_file('../dashboard/app.py',default_timeout=90).run().exception
