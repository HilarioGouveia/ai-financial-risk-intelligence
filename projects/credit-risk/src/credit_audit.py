"""Append-only SQLite audit trail for credit API requests (no applicant payloads)."""
import os
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Request
from starlette.responses import JSONResponse

AUDITED_PATHS = frozenset({"/credit/score", "/credit/decision", "/credit/explain"})


class AuditStore:
    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("CREDIT_AUDIT_DB", "artifacts/audit/credit_audit.sqlite3"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS audit_events (
                event_id TEXT PRIMARY KEY, occurred_at TEXT NOT NULL,
                request_id TEXT NOT NULL, endpoint TEXT NOT NULL,
                http_status INTEGER NOT NULL, duration_ms REAL NOT NULL,
                outcome TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_audit_occurred ON audit_events(occurred_at)")

    def _connect(self):
        db = sqlite3.connect(str(self.path), timeout=10)
        db.execute("PRAGMA busy_timeout=10000")
        return db

    def record(self, *, request_id, endpoint, http_status, duration_ms, outcome):
        if endpoint not in AUDITED_PATHS:
            raise ValueError("Endpoint not eligible for audit")
        if outcome not in ("success", "error"):
            raise ValueError("Invalid outcome")
        event_id = str(uuid.uuid4())
        with self._connect() as db:
            db.execute("""INSERT INTO audit_events
                (event_id, occurred_at, request_id, endpoint, http_status, duration_ms, outcome)
                VALUES (?, ?, ?, ?, ?, ?, ?)""", (
                event_id, datetime.now(timezone.utc).isoformat(), request_id,
                endpoint, int(http_status), round(float(duration_ms), 3), outcome))
        return event_id

    def list_recent(self, limit=20):
        limit = max(1, min(int(limit), 100))
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(
                "SELECT * FROM audit_events ORDER BY occurred_at DESC LIMIT ?", (limit,))]


def install_audit(app, store=None):
    """Install before ASGI startup. Fail closed when audit persistence fails."""
    store = store or AuditStore()
    app.state.credit_audit_store = store

    @app.middleware("http")
    async def audit_credit_requests(request: Request, call_next):
        if request.method != "POST" or request.url.path not in AUDITED_PATHS:
            return await call_next(request)
        request_id = str(uuid.uuid4())  # Never trust a caller-supplied ID
        start = time.perf_counter()
        try:
            response = await call_next(request)
            status = response.status_code
        except Exception:
            status = 500
            response = JSONResponse({"detail": "Internal server error"}, status_code=500)
        duration = (time.perf_counter() - start) * 1000
        try:
            store.record(request_id=request_id, endpoint=request.url.path,
                         http_status=status, duration_ms=duration,
                         outcome="success" if status < 400 else "error")
        except Exception:
            # Do not return a scoring/decision response without a durable audit record.
            return JSONResponse({"detail": "Audit persistence unavailable"}, status_code=503)
        response.headers["X-Audit-Request-ID"] = request_id
        return response
    return app
