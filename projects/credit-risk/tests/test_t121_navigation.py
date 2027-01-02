from pathlib import Path

def test_native_navigation_and_material_icons():
    code = (Path(__file__).resolve().parents[1] / 'dashboard/t121_app.py').read_text(encoding='utf-8')
    assert 'st.navigation(pages' in code and 'page.run()' in code
    assert 'st.radio(' not in code
    assert "'loan_percent_income'" not in code
    for icon in ('account_balance', 'description', 'monitoring', 'history', 'info'):
        assert f':material/{icon}:' in code
    assert 'CreditRiskAnalystAgent().analyze(applicant)' in code
