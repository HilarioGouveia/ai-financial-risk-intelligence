"""T13: privacy-conscious, offline reference-vs-current drift monitoring.

Raw input CSVs are read, never stored by this module. Only aggregate results
are persisted. No inference or credit decision is performed.
"""
from __future__ import annotations
import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

MIN_SAMPLE = 30


def _numeric(series):
    values = pd.to_numeric(series, errors='coerce').to_numpy(dtype=float)
    return values[np.isfinite(values)]


def _psi(ref_counts, cur_counts, epsilon=1e-6):
    """PSI with add-epsilon smoothing and renormalization."""
    r = np.asarray(ref_counts, dtype=float) + epsilon
    c = np.asarray(cur_counts, dtype=float) + epsilon
    r /= r.sum(); c /= c.sum()
    return float(np.sum((c-r) * np.log(c/r)))


def _numeric_drift(reference, current, bins=10):
    r, c = _numeric(reference), _numeric(current)
    if len(r) < MIN_SAMPLE or len(c) < MIN_SAMPLE:
        return {'status': 'insufficient_data', 'reference_n': len(r), 'current_n': len(c)}
    edges = np.unique(np.quantile(r, np.linspace(0, 1, bins+1)))
    if len(edges) < 2:
        # Constant reference: exact match is stable; other values trigger shift.
        value = r[0]
        edges = np.array([-np.inf, value, np.inf])
    else:
        edges[0] = -np.inf; edges[-1] = np.inf
    rcounts, _ = np.histogram(r, bins=edges)
    ccounts, _ = np.histogram(c, bins=edges)
    ks = ks_2samp(r, c)
    return {'status': 'ok', 'reference_n': len(r), 'current_n': len(c),
            'psi': round(_psi(rcounts, ccounts), 6),
            'ks_statistic': round(float(ks.statistic), 6),
            'ks_pvalue': round(float(ks.pvalue), 6),
            'bins': int(len(rcounts))}


def _categorical_drift(reference, current):
    r, c = reference.dropna().astype(str), current.dropna().astype(str)
    if len(r) < MIN_SAMPLE or len(c) < MIN_SAMPLE:
        return {'status': 'insufficient_data', 'reference_n': len(r), 'current_n': len(c)}
    cats = sorted(set(r) | set(c))
    rc = r.value_counts(); cc = c.value_counts()
    return {'status': 'ok', 'reference_n': len(r), 'current_n': len(c),
            'psi': round(_psi([rc.get(x,0) for x in cats], [cc.get(x,0) for x in cats]),6),
            'categories': len(cats)}


def compare(reference: pd.DataFrame, current: pd.DataFrame, *, numeric_features, categorical_features=(),
            psi_alert=0.25, model_version='credit-risk-t05-isotonic-candidate'):
    """Compare same-schema samples; thresholds are configurable demo heuristics."""
    if not 0 < psi_alert < 10: raise ValueError('Invalid alert threshold')
    fields = list(numeric_features) + list(categorical_features)
    if not fields or len(set(fields)) != len(fields): raise ValueError('Invalid feature selection')
    if any(field not in reference or field not in current for field in fields):
        raise ValueError('Missing reference/current feature')
    results = []
    for feature in numeric_features:
        result = _numeric_drift(reference[feature], current[feature])
        result.update(feature=feature, kind='numeric')
        result['alert'] = result['status']=='ok' and result['psi'] >= psi_alert
        results.append(result)
    for feature in categorical_features:
        result = _categorical_drift(reference[feature], current[feature])
        result.update(feature=feature, kind='categorical')
        result['alert'] = result['status']=='ok' and result['psi'] >= psi_alert
        results.append(result)
    return {'run_id': str(uuid.uuid4()), 'created_at_utc': datetime.now(timezone.utc).isoformat(),
            'model_version': model_version, 'reference_rows': len(reference), 'current_rows': len(current),
            'psi_alert_threshold': psi_alert, 'features': results,
            'alerts': sum(x['alert'] for x in results),
            'limitations': 'Distribution shift is not proof of model performance degradation. No outcome labels evaluated.'}


class DriftStore:
    """Append-only aggregate snapshots in a separate local SQLite database."""
    def __init__(self, path='artifacts/drift/credit_drift.sqlite3'):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.execute('CREATE TABLE IF NOT EXISTS drift_runs (run_id TEXT PRIMARY KEY, created_at_utc TEXT, model_version TEXT, reference_rows INTEGER, current_rows INTEGER, alerts INTEGER, report_json TEXT)')

    def save(self, report):
        with sqlite3.connect(self.path) as con:
            con.execute('INSERT INTO drift_runs VALUES (?,?,?,?,?,?,?)',
                (report['run_id'], report['created_at_utc'], report['model_version'], report['reference_rows'],
                 report['current_rows'], report['alerts'], json.dumps(report, ensure_ascii=False)))

    def recent(self, limit=20):
        limit=max(1,min(int(limit),100))
        with sqlite3.connect(self.path) as con:
            return [json.loads(row[0]) for row in con.execute('SELECT report_json FROM drift_runs ORDER BY created_at_utc DESC LIMIT ?', (limit,))]
