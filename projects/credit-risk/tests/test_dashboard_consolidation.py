from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from consolidate_dashboard import consolidate


def test_promotes_and_backs_up(tmp_path):
    dashboard = tmp_path / 'dashboard'
    dashboard.mkdir()
    old = dashboard / 'app.py'
    old.write_text('print("old")', encoding='utf-8')
    new = dashboard / 't122c_app.py'
    new.write_text('''import streamlit as st
# CreditRiskAnalystAgent report_view( st.altair_chart( st.session_state
page = st.navigation([])
''', encoding='utf-8')
    target, backup = consolidate(tmp_path)
    assert target.read_bytes() == new.read_bytes()
    assert backup is not None and backup.read_text() == 'print("old")'
    _, again = consolidate(tmp_path)
    assert again is None


def test_rejects_missing_source(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        consolidate(tmp_path)
