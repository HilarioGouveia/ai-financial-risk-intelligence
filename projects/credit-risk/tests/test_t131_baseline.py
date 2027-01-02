import json
import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.credit_baseline import make_baseline

def sample():
    return pd.DataFrame({**{f"f{i}":[i,i+1,i+2] for i in range(10)},"category":["A","B",None],"score":[0.1,0.5,0.9]})

def test_baseline_11_features_and_scores():
    x=make_baseline(sample(),[f"f{i}" for i in range(10)]+["category"],"score")
    assert len(x["features"])==11
    assert sum(x["calibrated_scores"]["counts"])==3
    assert x["features"]["category"]["missing"]==1

def test_reject_missing_feature():
    with pytest.raises(ValueError): make_baseline(sample(),[f"f{i}" for i in range(11)])

def test_reject_bad_scores():
    df=sample();df.loc[0,"score"]=1.2
    with pytest.raises(ValueError): make_baseline(df,[f"f{i}" for i in range(10)]+["category"],"score")

def test_reject_wrong_feature_count():
    with pytest.raises(ValueError): make_baseline(sample(),["f0"])
