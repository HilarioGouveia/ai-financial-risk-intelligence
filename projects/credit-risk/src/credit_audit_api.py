"""Run: uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000"""
from src.credit_explain_api import app
from src.credit_audit import install_audit

install_audit(app)
