"""T13.1: immutable development-population baseline, without retraining T05."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def make_baseline(frame: pd.DataFrame, features: list[str], score_column: str | None = None, bins: int = 10) -> dict:
    if len(features) != 11 or len(set(features)) != 11:
        raise ValueError("O contrato deve declarar exatamente 11 features distintas")
    if frame.empty or frame.columns.duplicated().any():
        raise ValueError("Dataset vazio ou colunas duplicadas")
    absent = set(features) - set(frame.columns)
    if absent:
        raise ValueError(f"Features ausentes: {sorted(absent)}")
    if score_column and score_column not in frame:
        raise ValueError("Coluna de scores ausente")
    result = {}
    for name in features:
        series = frame[name]
        missing = int(series.isna().sum())
        if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
            valid = pd.to_numeric(series, errors="raise").dropna().astype(float)
            if not valid.map(math.isfinite).all():
                raise ValueError(f"Valores não finitos: {name}")
            if valid.empty:
                result[name] = {"kind":"numeric", "missing":missing, "count":0, "edges":[], "counts":[]}
            else:
                # Quantile-derived common reference edges; collapse duplicate quantiles.
                import numpy as np
                edges = sorted(set(float(x) for x in np.quantile(valid.to_numpy(), np.linspace(0,1,bins+1))))
                if len(edges) == 1:
                    edges = [edges[0], edges[0]]
                    counts = [len(valid)]
                else:
                    edges[0], edges[-1] = float("-inf"), float("inf")
                    counts = np.histogram(valid, bins=edges)[0].astype(int).tolist()
                result[name] = {"kind":"numeric", "missing":missing, "count":len(valid), "edges":[str(x) if not math.isfinite(x) else x for x in edges], "counts":counts}
        else:
            counts = series.dropna().astype(str).value_counts().sort_index()
            result[name] = {"kind":"categorical", "missing":missing, "count":int(counts.sum()), "counts":{str(k):int(v) for k,v in counts.items()}}
    scores = None
    if score_column:
        values = pd.to_numeric(frame[score_column], errors="raise")
        if values.isna().any() or not values.map(math.isfinite).all() or not values.between(0,1).all():
            raise ValueError("Scores devem ser probabilidades finitas entre 0 e 1")
        import numpy as np
        counts, edges = np.histogram(values, bins=np.linspace(0,1,11))
        scores = {"count":len(values), "edges":edges.tolist(), "counts":counts.tolist()}
    return {"features":result, "calibrated_scores":scores}


def main(argv=None):
    parser=argparse.ArgumentParser(description="T13.1 baseline de desenvolvimento, sem retreinar T05")
    parser.add_argument("--x-dev", type=Path, required=True, help="CSV X_dev original, sem dados sintéticos")
    parser.add_argument("--features-json", type=Path, required=True, help="JSON array com 11 nomes na ordem do contrato T05")
    parser.add_argument("--score-column", help="Coluna de scores calibrados já gerados pelo T05 real")
    parser.add_argument("--score-provenance", help="Caminho de artefato/execução que comprova a origem dos scores T05")
    parser.add_argument("--output", type=Path, default=Path("artifacts/drift/baseline_t05_development_v1.json"))
    args=parser.parse_args(argv)
    if args.score_column and not args.score_provenance:
        parser.error("--score-provenance é obrigatório quando há scores")
    features=json.loads(args.features_json.read_text(encoding="utf-8"))
    if not isinstance(features,list) or not all(isinstance(x,str) for x in features):
        parser.error("features-json deve conter lista de strings")
    frame=pd.read_csv(args.x_dev)
    stats=make_baseline(frame,features,args.score_column)
    manifest={"baseline_id":"credit-risk-t05-development-v1", "baseline_version":"1.0.0", "model_version":"credit-risk-t05-isotonic-candidate", "reference_partition":"X_dev", "reference_type":"development_population", "independent_from_training":False, "scores_in_sample":True, "sample_size":len(frame), "feature_count":11, "feature_names":features, "dataset_sha256":sha256(args.x_dev), "features_contract_sha256":sha256(args.features_json), "score_provenance":args.score_provenance, "score_status":"provided_from_T05_unverified" if args.score_column else "pending_T05_scores", "psi_warning_threshold":0.10, "psi_alert_threshold":0.25, "status":"pending_validation", "validation_checks":{"origin_documented":False,"partition_verified":False,"t05_scores_reproduced":False,"thresholds_approved":False}, "generated_at_utc":datetime.now(timezone.utc).isoformat(), "statistics":stats}
    # Never overwrite an existing baseline: require new version for changes.
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(manifest,out,ensure_ascii=False,indent=2,allow_nan=False)
    print(f"Baseline pendente criada: {args.output}")

if __name__ == "__main__":
    main()
