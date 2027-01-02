"""T13.1-E: non-breaking enrichment of existing drift comparison results."""
from __future__ import annotations
from copy import deepcopy
import math
from typing import Mapping
import pandas as pd
from src.credit_baseline_governance import psi_status, missing_comparison


def enrich_comparison(existing: Mapping, baseline: Mapping, current: pd.DataFrame, *, missing_warning_pp: float = 5.0) -> dict:
    """Add baseline-aware PSI status and missingness without changing existing fields.

    Expected existing format: {"features": {name: {"psi": number, ...}}}.
    Baseline format: {"statistics": {"features": {name: {"missing": int, "count": int, ...}}}}.
    Existing PSI calculation (including unknown categories) is left untouched.
    """
    if not isinstance(existing, Mapping) or not isinstance(baseline, Mapping):
        raise ValueError("Resultados e baseline devem ser mapeamentos")
    if baseline.get("status") != "pending_validation":
        raise ValueError("Esperada baseline de desenvolvimento pendente")
    if not math.isfinite(missing_warning_pp) or missing_warning_pp < 0:
        raise ValueError("Limite de ausencias invalido")
    result = deepcopy(dict(existing))
    features = result.get("features")
    reference = baseline.get("statistics", {}).get("features", {})
    if not isinstance(features, dict) or not isinstance(reference, dict):
        raise ValueError("Formato de comparacao ou baseline incompativel")
    for name, item in features.items():
        if name not in reference or name not in current.columns:
            raise ValueError(f"Feature nao encontrada: {name}")
        if not isinstance(item, dict):
            raise ValueError(f"Resultado de feature invalido para {name}")
        if item.get("status") == "insufficient_data" and "psi" not in item:
            item["psi_status"] = "dados_insuficientes"
        elif "psi" in item:
            item["psi_status"] = psi_status(item["psi"], baseline)
        else:
            raise ValueError(f"PSI ausente para {name}")
        ref = reference[name]
        missing = int(ref["missing"])
        observed = int(ref["count"])
        current_missing = int(current[name].isna().sum())
        item["missingness"] = missing_comparison(
            missing, missing + observed, current_missing, len(current), missing_warning_pp
        )
        item["missingness"]["reference_missing_count"] = missing
        item["missingness"]["current_missing_count"] = current_missing
    result["baseline_status"] = baseline["status"]
    result["psi_thresholds"] = {"warning": baseline["psi_warning_threshold"], "alert": baseline["psi_alert_threshold"]}
    return result


def enrich_comparison_list(existing: Mapping, baseline: Mapping, current: pd.DataFrame, *, missing_warning_pp: float = 5.0) -> dict:
    """Enrich the current T13 list-shaped result without changing its shape."""
    if not isinstance(existing, Mapping) or not isinstance(existing.get("features"), list):
        raise ValueError("Esperado resultado T13 com features em lista")
    original = deepcopy(dict(existing))
    items = original["features"]
    names = [item.get("feature") for item in items if isinstance(item, dict)]
    if len(names) != len(items) or len(set(names)) != len(names):
        raise ValueError("Lista de features inválida ou duplicada")
    mapped = {
        item["feature"]: {key: value for key, value in item.items() if key != "feature"}
        for item in items
    }
    enriched = enrich_comparison(
        {"features": mapped}, baseline, current, missing_warning_pp=missing_warning_pp
    )
    original["features"] = [
        {**item, **enriched["features"][item["feature"]]} for item in items
    ]
    original["baseline_status"] = enriched["baseline_status"]
    original["psi_thresholds"] = enriched["psi_thresholds"]
    original["missingness_warning_pp"] = missing_warning_pp
    return original
