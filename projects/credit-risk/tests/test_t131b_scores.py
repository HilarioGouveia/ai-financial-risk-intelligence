import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.credit_baseline_t05_scores import score_twice

def test_scores_validos():
    f=pd.DataFrame({"a":[1,2]})
    assert score_twice(f,["a"],lambda x:[0.2,0.8]).tolist()==[0.2,0.8]

def test_rejeita_tamanho():
    with pytest.raises(ValueError):score_twice(pd.DataFrame({"a":[1,2]}),["a"],lambda x:[0.2])

def test_rejeita_nan():
    with pytest.raises(ValueError):score_twice(pd.DataFrame({"a":[1,2]}),["a"],lambda x:[0.2,float("nan")])

def test_rejeita_nao_determinismo():
    n=iter([[0.2,0.3],[0.2,0.4]])
    with pytest.raises(ValueError):score_twice(pd.DataFrame({"a":[1,2]}),["a"],lambda x:next(n))
