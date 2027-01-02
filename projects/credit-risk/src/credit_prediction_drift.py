"""T13.1-F prediction drift using aggregate T05 calibrated-score reference."""
from __future__ import annotations
import importlib
import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
from src.credit_baseline_t05_scores import digest


def psi_from_counts(reference, current, epsilon=1e-6):
    ref=np.asarray(reference,dtype=float)
    cur=np.asarray(current,dtype=float)
    if ref.ndim!=1 or cur.shape!=ref.shape or len(ref)<1:
        raise ValueError("Histogramas incompatíveis")
    if not np.isfinite(ref).all() or not np.isfinite(cur).all() or (ref<0).any() or (cur<0).any() or ref.sum()<=0 or cur.sum()<=0:
        raise ValueError("Contagens inválidas")
    p=ref/ref.sum();q=cur/cur.sum()
    # Symmetric additive smoothing for zero-frequency bins.
    p=(p+epsilon)/(1+epsilon*len(p));q=(q+epsilon)/(1+epsilon*len(q))
    return float(np.sum((q-p)*np.log(q/p)))


def classify(value, baseline):
    warn=float(baseline["psi_warning_threshold"])
    alert=float(baseline["psi_alert_threshold"])
    if not 0<=warn<alert or not math.isfinite(value) or value<0:
        raise ValueError("PSI ou limiares inválidos")
    return "alerta" if value>=alert else "atencao" if value>=warn else "estavel"


def prediction_drift(baseline, current_scores):
    if baseline.get("status")!="pending_validation":
        raise ValueError("Baseline governada pendente esperada")
    score_stats=baseline.get("statistics",{}).get("calibrated_scores")
    if not isinstance(score_stats,dict):
        raise ValueError("Baseline sem scores calibrados agregados")
    edges=np.asarray(score_stats["edges"],dtype=float)
    counts=np.asarray(score_stats["counts"],dtype=int)
    if len(edges)!=len(counts)+1 or not np.isfinite(edges).all() or not np.all(np.diff(edges)>0) or edges[0]>0 or edges[-1]<1:
        raise ValueError("Intervalos da baseline inválidos")
    if counts.sum()!=int(score_stats["count"]):
        raise ValueError("Contagem da baseline inconsistente")
    scores=np.asarray(current_scores,dtype=float)
    if scores.ndim!=1 or not len(scores) or not np.isfinite(scores).all() or (scores<0).any() or (scores>1).any():
        raise ValueError("Scores atuais devem ser PDs finitas em [0,1]")
    current=np.histogram(scores,bins=edges)[0]
    if current.sum()!=len(scores):
        raise ValueError("Scores fora dos intervalos da referência")
    psi=psi_from_counts(counts,current)
    return {"metric":"prediction_drift_psi", "model_version":baseline.get("model_version"),
            "baseline_id":baseline.get("baseline_id"), "baseline_status":baseline["status"],
            "reference_count":int(counts.sum()),"current_count":int(len(scores)),
            "bin_edges":edges.tolist(),"reference_counts":counts.tolist(),"current_counts":current.tolist(),
            "psi":psi,"status":classify(psi,baseline),
            "warning_threshold":float(baseline["psi_warning_threshold"]),
            "alert_threshold":float(baseline["psi_alert_threshold"]),
            "interpretation":"Distribution shift only; not model performance degradation."}


def run_with_t05(baseline, current:pd.DataFrame, feature_names:list[str], predictor, *, model_artifact_path=None):
    if len(feature_names)!=11 or len(set(feature_names))!=11 or not all(x in current for x in feature_names):
        raise ValueError("Contrato de 11 features inválido")
    artifact_hash = None
    if model_artifact_path is not None:
        artifact = Path(model_artifact_path)
        if not artifact.is_file():
            raise FileNotFoundError("Artefato T05 não encontrado")
        artifact_hash = digest(artifact)
        if artifact_hash != baseline.get("model_artifact_sha256"):
            raise ValueError("Hash do artefato T05 não corresponde à baseline")
    scores=np.asarray(predictor(current.loc[:,feature_names].copy(deep=True)),dtype=float)
    if scores.shape!=(len(current),):
        raise ValueError("Inferência T05 retornou tamanho incorreto")
    result = prediction_drift(baseline,scores)
    if artifact_hash is not None:
        result["model_artifact_sha256"] = artifact_hash
    return result


def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--current-csv",type=Path,required=True)
    p.add_argument("--features-json",type=Path,required=True)
    p.add_argument("--predict",required=True,help="Real T05 calibrated inference module:function")
    p.add_argument("--model-artifact",type=Path,default=Path("artifacts/t05/t05_calibrated_pipeline.joblib"))
    p.add_argument("--output",type=Path,default=Path("artifacts/drift/prediction_drift_summary.json"))
    a=p.parse_args()
    mod,sep,name=a.predict.partition(":")
    if not sep: p.error("--predict must be module:function")
    fn=getattr(importlib.import_module(mod),name)
    baseline=json.loads(a.baseline.read_text(encoding="utf-8"))
    names=json.loads(a.features_json.read_text(encoding="utf-8"))
    current=pd.read_csv(a.current_csv)
    result=run_with_t05(baseline,current,names,fn,model_artifact_path=a.model_artifact)
    result["inference_callable"]=a.predict
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(f"Prediction drift PSI={result['psi']:.6f} status={result['status']}")

if __name__=="__main__":main()
