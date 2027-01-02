import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from src.t131h_operational_validation import validate,REQUIRED
B={"status":"pending_validation","baseline_id":"t05"}
def test_no_current_sample_deferred():
 r=validate(B,{})
 assert r["decision"]=="deferred" and not r["human_approval"]
def test_all_evidence_never_approves():
 e={k:True for k in REQUIRED}
 e.update(current_sample={"source":"authorized","authorization_reference":"approval-ref","sha256":"a"*64,"record_count":100,"collection_period":"period"},test_log_sha256="b"*64,git_commit="commit",threshold_justification="reviewed",data_drift_result={},prediction_drift_result={},missingness_result={})
 r=validate(B,e)
 assert r["complete"] and r["decision"]=="ready_for_human_review" and not r["human_approval"]
def test_incomplete_sample_blocks():
 e={k:True for k in REQUIRED}
 r=validate(B,e)
 assert "sample_provenance_complete" in r["missing_checks"]
def test_nonpending_rejected():
 with pytest.raises(ValueError):validate({"status":"validated"},{})
