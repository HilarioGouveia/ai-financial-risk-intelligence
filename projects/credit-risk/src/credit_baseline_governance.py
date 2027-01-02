"""T13.1-D governance and drift helpers; no automatic approval."""
import argparse
import json
from pathlib import Path


def psi_status(psi, manifest):
    warning=float(manifest["psi_warning_threshold"])
    alert=float(manifest["psi_alert_threshold"])
    if not 0 <= warning < alert:
        raise ValueError("Limiares PSI invalidos")
    if psi is None or not isinstance(psi,(float,int)) or not 0 <= psi < float("inf"):
        raise ValueError("PSI invalido")
    return "alerta" if psi >= alert else "atencao" if psi >= warning else "estavel"


def missing_comparison(reference_missing, reference_count, current_missing, current_count, warning_pp=5.0):
    if any(not isinstance(x,int) or isinstance(x,bool) for x in (reference_missing,reference_count,current_missing,current_count)):
        raise ValueError("Contagens devem ser inteiras")
    if not (0 <= reference_missing <= reference_count and 0 <= current_missing <= current_count):
        raise ValueError("Contagens invalidas")
    if reference_count == 0 or current_count == 0:
        raise ValueError("Amostra vazia")
    ref=reference_missing/reference_count
    cur=current_missing/current_count
    delta=(cur-ref)*100
    return {"reference_missing_rate":ref,"current_missing_rate":cur,"delta_percentage_points":delta,"warning":abs(delta)>=warning_pp}


def revise(manifest, bronze_sha256, dataset_id, dataset_version, cleaning_procedure, split_procedure, pipeline_id, evidence):
    required=[bronze_sha256,dataset_id,dataset_version,cleaning_procedure,split_procedure,pipeline_id,evidence]
    if any(not isinstance(x,str) or not x.strip() for x in required):
        raise ValueError("Metadados de proveniencia obrigatorios")
    if len(bronze_sha256)!=64 or any(c not in '0123456789abcdefABCDEF' for c in bronze_sha256):
        raise ValueError("SHA-256 Bronze deve ser completo")
    if manifest.get("status")!="pending_validation":
        raise ValueError("Somente baseline pendente pode ser revisada")
    out=json.loads(json.dumps(manifest))
    out["baseline_id"]=str(manifest["baseline_id"])+"-governance-r1"
    out["parent_baseline_id"]=manifest["baseline_id"]
    out["bronze_sha256"]=bronze_sha256.lower()
    out["provenance"]={"dataset_id":dataset_id,"dataset_version":dataset_version,"cleaning_procedure":cleaning_procedure,"split_procedure":split_procedure,"pipeline_id":pipeline_id,"evidence_document":evidence}
    out["human_approval"]={"approved":False,"reviewer":None,"reviewed_at_utc":None,"evidence_document":evidence}
    out["status"]="pending_validation"
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--bronze-sha256",required=True)
    p.add_argument("--dataset-id",required=True)
    p.add_argument("--dataset-version",required=True)
    p.add_argument("--cleaning-procedure",required=True)
    p.add_argument("--split-procedure",required=True)
    p.add_argument("--pipeline-id",required=True)
    p.add_argument("--evidence",default="T13_1_FORMAL_VALIDATION.md")
    p.add_argument("--output",type=Path,default=Path("artifacts/drift/baseline_t05_development_v1_governance_r1.json"))
    a=p.parse_args()
    m=json.loads(a.baseline.read_text(encoding="utf-8"))
    out=revise(m,a.bronze_sha256,a.dataset_id,a.dataset_version,a.cleaning_procedure,a.split_procedure,a.pipeline_id,a.evidence)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x",encoding="utf-8") as f: json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(f"Criada revisao pendente: {a.output}")

if __name__=="__main__": main()
