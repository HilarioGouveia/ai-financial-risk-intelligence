from datetime import datetime, timedelta, timezone
from src.credit_audit import AuditStore
from src.credit_monitoring import percentile, summarize


def test_empty_or_missing_database(tmp_path):
    result = summarize(tmp_path / 'missing.db', hours=24)
    assert result['total'] == 0 and result['p95_ms'] is None


def test_metrics_and_endpoints(tmp_path):
    store = AuditStore(tmp_path / 'audit.db')
    store.record(request_id='a', endpoint='/credit/score', http_status=200, duration_ms=100, outcome='success')
    store.record(request_id='b', endpoint='/credit/score', http_status=422, duration_ms=300, outcome='error')
    store.record(request_id='c', endpoint='/credit/explain', http_status=200, duration_ms=500, outcome='success')
    data = summarize(store.path, hours=1)
    assert data['total'] == 3 and data['errors'] == 1
    assert data['error_rate_pct'] == 33.33
    assert data['p50_ms'] == 300 and data['p95_ms'] == 480
    assert len(data['by_endpoint']) == 2
    assert sum(row['requests'] for row in data['by_hour']) == 3


def test_percentiles_and_window(tmp_path):
    assert percentile([], .95) is None
    assert percentile([17], .95) == 17
    store = AuditStore(tmp_path / 'audit.db')
    store.record(request_id='a', endpoint='/credit/decision', http_status=200, duration_ms=40, outcome='success')
    later = datetime.now(timezone.utc) + timedelta(hours=2)
    assert summarize(store.path, hours=1, now=later)['total'] == 0
