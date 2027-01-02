import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.credit_prediction_drift import prediction_drift,psi_from_counts,run_with_t05

def baseline():
 return {"status":"pending_validation","baseline_id":"b1","model_version":"T05","psi_warning_threshold":.1,"psi_alert_threshold":.25,"statistics":{"calibrated_scores":{"edges":[0,.5,1],"counts":[5,5],"count":10}}}

def test_same_distribution_zero_psi():
 r=prediction_drift(baseline(),[.1]*5+[.9]*5)
 assert r["psi"]==pytest.approx(0) and r["status"]=="estavel"
 assert r["current_count"]==10

def test_shift_alert():
 r=prediction_drift(baseline(),[.1]*10)
 assert r["status"]=="alerta"

def test_bad_score_rejected():
 with pytest.raises(ValueError):prediction_drift(baseline(),[float("nan")])

def test_missing_baseline_rejected():
 b=baseline();b["statistics"]={}
 with pytest.raises(ValueError):prediction_drift(b,[.2])

def test_real_adapter_contract():
 df=pd.DataFrame({f"f{i}":[1,2] for i in range(11)})
 r=run_with_t05(baseline(),df,list(df.columns),lambda x:np.array([.1,.9]))
 assert r["current_count"]==2

def test_artifact_hash_must_match_baseline(tmp_path):
 model=tmp_path/"model.joblib";model.write_bytes(b"trusted local model bytes")
 b=baseline();b["model_artifact_sha256"]=__import__('hashlib').sha256(model.read_bytes()).hexdigest()
 df=pd.DataFrame({f"f{i}":[1,2] for i in range(11)})
 r=run_with_t05(b,df,list(df.columns),lambda x:np.array([.1,.9]),model_artifact_path=model)
 assert r["model_artifact_sha256"]==b["model_artifact_sha256"]
 model.write_bytes(b"different bytes")
 with pytest.raises(ValueError):
  run_with_t05(b,df,list(df.columns),lambda x:np.array([.1,.9]),model_artifact_path=model)
