import numpy as np
import pandas as pd
import pytest
from src.credit_drift import compare, DriftStore


def test_same_distribution_no_alert():
    df=pd.DataFrame({'score':np.linspace(0,1,100),'grade':['A','B']*50})
    report=compare(df,df.copy(),numeric_features=['score'],categorical_features=['grade'])
    assert report['alerts']==0
    assert all(x['psi']==0 for x in report['features'])


def test_shift_triggers_alert():
    ref=pd.DataFrame({'score':np.linspace(.01,.5,100)})
    cur=pd.DataFrame({'score':np.linspace(.5,.99,100)})
    report=compare(ref,cur,numeric_features=['score'],psi_alert=.25)
    assert report['alerts']==1 and report['features'][0]['ks_statistic']>.8


def test_missing_column_rejected():
    with pytest.raises(ValueError):
        compare(pd.DataFrame({'x':[1]}),pd.DataFrame({'y':[1]}),numeric_features=['x'])


def test_insufficient_sample_no_alert():
    df=pd.DataFrame({'x':[1,2,3]})
    r=compare(df,df,numeric_features=['x'])
    assert r['alerts']==0 and r['features'][0]['status']=='insufficient_data'


def test_persistent_aggregates_only(tmp_path):
    df=pd.DataFrame({'score':np.linspace(0,1,100)})
    r=compare(df,df,numeric_features=['score'])
    store=DriftStore(tmp_path/'drift.db');store.save(r)
    assert store.recent()[0]['run_id']==r['run_id']
    assert 'score' in store.recent()[0]['features'][0]['feature']
    assert 'raw_rows' not in str(store.recent())
