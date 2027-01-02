"""T13.1-B: append verified-shape T05 scores as a new immutable baseline revision."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

def predict_t05_real(frame):
    """Use the project's existing calibrated T05 inference service; never fit."""
    from src.credit_scoring_service import CreditScoringService
    return CreditScoringService().predict_probabilities(frame)


def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""): h.update(block)
    return h.hexdigest()


def score_twice(frame, features, predict):
    def once():
        values=np.asarray(predict(frame.loc[:,features].copy(deep=True)),dtype=float)
        if values.shape != (len(frame),) or not np.isfinite(values).all() or ((values<0)|(values>1)).any():
            raise ValueError("T05 deve produzir uma PD calibrada valida por linha")
        return values
    first,second=once(),once()
    if not np.array_equal(first,second):
        raise ValueError("Inferencia T05 nao deterministica em duas execucoes")
    return first


def build(manifest, xdev, features, predict, artifact_path, xdev_path, contract_path):
    if manifest.get("status") != "pending_validation" or manifest.get("reference_partition") != "X_dev":
        raise ValueError("Somente baseline X_dev pendente e permitida")
    if manifest.get("independent_from_training") is not False:
        raise ValueError("Referencia deve ser identificada como dependente do treino")
    if len(features)!=11 or features!=manifest.get("feature_names"):
        raise ValueError("Ordem das 11 features nao corresponde ao manifesto")
    if len(xdev)!=manifest.get("sample_size") or len(xdev)!=25927:
        raise ValueError("Amostra deve corresponder aos 25.927 registros declarados")
    if digest(xdev_path)!=manifest.get("dataset_sha256"):
        raise ValueError("Hash de X_dev divergente")
    if digest(contract_path)!=manifest.get("features_contract_sha256"):
        raise ValueError("Hash do contrato divergente")
    if not Path(artifact_path).is_file():
        raise FileNotFoundError("Artefato T05 inexistente")
    scores=score_twice(xdev,features,predict)
    counts,edges=np.histogram(scores,bins=np.linspace(0,1,11))
    output=json.loads(json.dumps(manifest))
    output["baseline_id"]="credit-risk-t05-development-v1-scores-r1"
    output["parent_baseline_id"]=manifest["baseline_id"]
    output["status"]="pending_validation"
    output["scores_in_sample"]=True
    output["score_status"]="t05_inference_executed_pending_artifact_review"
    output["model_artifact_sha256"]=digest(artifact_path)
    output["model_artifact_path"]=str(artifact_path)
    output["statistics"]["calibrated_scores"]={"count":len(scores),"edges":edges.tolist(),"counts":counts.tolist()}
    output["validation_checks"]={"origin_documented":False,"partition_verified":False,"t05_artifact_identity_verified":False,"t05_scores_reproduced":True,"thresholds_approved":False}
    return output


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--x-dev",type=Path,required=True)
    p.add_argument("--features-json",type=Path,required=True)
    p.add_argument("--model-artifact",type=Path,required=True)
    p.add_argument("--predict",required=True,help="Existing T05 callable module:function; calibrated PD on DataFrame")
    p.add_argument("--output",type=Path,default=Path("artifacts/drift/baseline_t05_development_v1_scores_r1.json"))
    a=p.parse_args()
    module,sep,name=a.predict.partition(":")
    if not sep: p.error("--predict must be module:function")
    fn=getattr(importlib.import_module(module),name)
    manifest=json.loads(a.baseline.read_text(encoding="utf-8"))
    features=json.loads(a.features_json.read_text(encoding="utf-8"))
    frame=pd.read_csv(a.x_dev)
    result=build(manifest,frame,features,fn,a.model_artifact,a.x_dev,a.features_json)
    result["inference_callable"]=a.predict
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(f"Criado {a.output}; status=pending_validation; scores={len(frame)}")

if __name__=="__main__": main()
