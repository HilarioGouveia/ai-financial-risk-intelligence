from pathlib import Path


def test_page_uses_agent_without_reimplementing_scoring():
    page = Path(__file__).resolve().parents[1] / 'dashboard/pages/2_Relatorio_do_Analista.py'
    content = page.read_text(encoding='utf-8')
    assert 'CreditRiskAnalystAgent().analyze(applicant)' in content
    assert 'human_review_required' not in content or 'revisão humana' in content.lower()
    # The strict API derives this feature internally; sending it is an extra-field 422.
    assert 'loan_percent_income' not in content
    assert 'st.download_button' in content
