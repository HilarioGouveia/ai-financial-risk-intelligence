from pathlib import Path

def test_polish_structure():
    code=(Path(__file__).resolve().parents[1]/'dashboard/t122c_app.py').read_text(encoding='utf-8')
    for part in ('st.navigation(pages','page.run()','st.session_state','expanded=not bool','Nova análise',
                 't12footer','st.download_button','st.altair_chart','CreditRiskAnalystAgent().analyze(applicant)'):
        assert part in code
    assert 'st.radio(' not in code
    assert "'loan_percent_income'" not in code
