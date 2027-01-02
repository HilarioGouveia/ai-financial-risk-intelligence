"""T13.1-H evidence gate. Never approves a baseline automatically."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

REQUIRED = ("authorized_current_sample", "sample_distinct_from_x_dev", "feature_contract_verified", "data_drift_executed", "missingness_executed", "prediction_drift_executed", "dashboard_reviewed", "thresholds_reviewed")

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""): h.update(block)
    return h.hexdigest()

def validate(baseline:dict, evidence:dict)->dict:
    if baseline.get("status")!="pending_validation":
        raise ValueError("Esta ferramenta só avalia baseline pendente")
    if not isinstance(evidence,dict):
        raise ValueError("Evidências inválidas")
    checks={key:evidence.get(key) is True for key in REQUIRED}
    sample=evidence.get("current_sample",{})
    sample_fields=("source","authorization_reference","sha256","record_count","collection_period")
    complete_sample=bool(isinstance(sample,dict) and all(sample.get(k) for k in sample_fields))
    if complete_sample:
        digest=sample["sha256"]
        complete_sample=isinstance(digest,str) and len(digest)==64 and all(c in '0123456789abcdefABCDEF' for c in digest)
        complete_sample=complete_sample and isinstance(sample["record_count"],int) and sample["record_count"]>0
    checks["sample_provenance_complete"]=complete_sample
    checks["test_evidence_present"]=bool(evidence.get("test_log_sha256") and evidence.get("git_commit"))
    checks["threshold_justification_present"]=bool(evidence.get("threshold_justification"))
    checks["data_drift_result_present"]=isinstance(evidence.get("data_drift_result"),dict)
    checks["prediction_drift_result_present"]=isinstance(evidence.get("prediction_drift_result"),dict)
    checks["missingness_result_present"]=isinstance(evidence.get("missingness_result"),dict)
    # A complete checklist is not a human approval.
    return {"baseline_id":baseline.get("baseline_id"),"baseline_status":"pending_validation",
            "checks":checks,"complete":all(checks.values()),
            "decision":"ready_for_human_review" if all(checks.values()) else "deferred",
            "human_approval":False,
            "missing_checks":[k for k,v in checks.items() if not v]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--output",type=Path,default=Path("artifacts/drift/t131h_validation_report.json"))
    a=p.parse_args()
    b=json.loads(a.baseline.read_text(encoding="utf-8"))
    e=json.loads(a.evidence.read_text(encoding="utf-8"))
    result=validate(b,e)
    result["baseline_manifest_sha256"]=sha(a.baseline)
    result["evidence_sha256"]=sha(a.evidence)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,ensure_ascii=False)
    print(f"{result['decision']}: {len(result['missing_checks'])} verificações pendentes. Aprovação humana: NÃO")

if __name__=="__main__":main()
