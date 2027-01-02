"""Read-only metrics computed from the existing SQLite audit schema."""
import os
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import fmean


def percentile(values, fraction):
    """Linear interpolation on sorted observations; singleton returns itself."""
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lo = int(position)
    hi = min(lo + 1, len(ordered) - 1)
    return round(ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo), 2)


def summarize(db_path=None, *, hours=24, now=None):
    if not 1 <= hours <= 24 * 90:
        raise ValueError('hours must be between 1 and 2160')
    path = Path(db_path or os.environ.get('CREDIT_AUDIT_DB', 'artifacts/audit/credit_audit.sqlite3'))
    end = now or datetime.now(timezone.utc)
    if end.tzinfo is None:
        raise ValueError('now must be timezone-aware')
    start = end - timedelta(hours=hours)
    result = {'window_hours': hours, 'total': 0, 'errors': 0, 'error_rate_pct': 0.0,
              'avg_ms': None, 'p50_ms': None, 'p95_ms': None,
              'by_endpoint': [], 'by_hour': []}
    if not path.is_file():
        return result
    with sqlite3.connect(f'file:{path.resolve().as_posix()}?mode=ro', uri=True) as db:
        rows = db.execute('''SELECT occurred_at, endpoint, http_status, duration_ms
                             FROM audit_events WHERE occurred_at >= ? AND occurred_at <= ?''',
                          (start.isoformat(), end.isoformat())).fetchall()
    groups = defaultdict(list)
    hours_count = Counter()
    durations = []
    errors = 0
    for timestamp, endpoint, status, duration in rows:
        failed = int(status >= 400)
        errors += failed
        durations.append(float(duration))
        groups[endpoint].append((float(duration), failed))
        hour_key = datetime.fromisoformat(timestamp).astimezone(timezone.utc).strftime('%Y-%m-%d %H:00')
        hours_count[hour_key] += 1
    result.update(total=len(rows), errors=errors,
                  error_rate_pct=round(100 * errors / len(rows), 2) if rows else 0.0,
                  avg_ms=round(fmean(durations), 2) if durations else None,
                  p50_ms=percentile(durations, .5), p95_ms=percentile(durations, .95))
    for endpoint, items in sorted(groups.items()):
        ds = [v for v, _ in items]
        e = sum(flag for _, flag in items)
        result['by_endpoint'].append({'endpoint': endpoint, 'requests': len(items),
                                      'errors': e, 'error_rate_pct': round(100 * e / len(items), 2),
                                      'avg_ms': round(fmean(ds), 2),
                                      'p50_ms': percentile(ds, .5), 'p95_ms': percentile(ds, .95)})
    result['by_hour'] = [{'hour_utc': k, 'requests': v} for k, v in sorted(hours_count.items())]
    return result
