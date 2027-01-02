import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.credit_baseline_governance import psi_status,missing_comparison,revise
M={"baseline_id":"b1","status":"pending_validation","psi_warning_threshold":0.10,"psi_alert_threshold":0.25}
def test_psi_thresholds():
    assert [psi_status(x,M) for x in (0.09,0.10,0.249,0.25)]==["estavel","atencao","atencao","alerta"]
def test_missing_rates():
    r=missing_comparison(1,100,10,100)
    assert r["delta_percentage_points"]==pytest.approx(9)
    assert r["warning"]
def test_invalid_counts():
    with pytest.raises(ValueError): missing_comparison(2,1,0,1)
def test_revision_pending():
    x=revise(M,"a"*64,"bronze","v1","clean","split","T05","evidence.md")
    assert x["status"]=="pending_validation" and not x["human_approval"]["approved"]
    assert x["parent_baseline_id"]=="b1"
def test_incomplete_provenance_rejected():
    with pytest.raises(ValueError):revise(M,"a"*64,"","v1","clean","split","T05","evidence.md")
