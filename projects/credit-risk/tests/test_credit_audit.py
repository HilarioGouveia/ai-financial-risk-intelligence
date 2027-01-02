import sqlite3
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.credit_audit import AuditStore, install_audit


def test_persistence_and_no_payload(tmp_path):
    path = tmp_path / "audit.sqlite3"
    store = AuditStore(path)
    app = FastAPI()
    @app.post('/credit/score')
    def score(data: dict):
        return {"probability_default": 0.2}
    install_audit(app, store)
    with TestClient(app) as client:
        response = client.post('/credit/score', json={"person_income": 123456})
        assert response.status_code == 200
        assert response.headers['X-Audit-Request-ID']
    rows = AuditStore(path).list_recent()
    assert len(rows) == 1 and rows[0]['http_status'] == 200
    assert '123456' not in str(rows)
    assert 'person_income' not in str(rows)


def test_failed_validation_is_audited(tmp_path):
    store = AuditStore(tmp_path / 'audit.db')
    app = FastAPI()
    @app.post('/credit/decision')
    def decision(value: int):
        return {"ok": True}
    install_audit(app, store)
    with TestClient(app) as client:
        assert client.post('/credit/decision').status_code == 422
    assert store.list_recent()[0]['outcome'] == 'error'


def test_fail_closed(tmp_path):
    store = AuditStore(tmp_path / 'audit.db')
    app = FastAPI()
    @app.post('/credit/explain')
    def explain():
        return {"ok": True}
    install_audit(app, store)
    def fail(**kwargs):
        raise sqlite3.OperationalError('disk unavailable')
    store.record = fail
    with TestClient(app) as client:
        assert client.post('/credit/explain').status_code == 503
