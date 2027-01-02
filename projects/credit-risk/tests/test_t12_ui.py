from pathlib import Path

def test_t12_contains_all_sections_and_reuses_agent():
    code = (Path(__file__).resolve().parents[1] / 'dashboard/t12_app.py').read_text(encoding='utf-8')
    for value in ('Simulação de Crédito', 'Relatório do Analista', 'Monitoramento', 'Auditoria', 'Sobre', 'CreditRiskAnalystAgent().analyze(applicant)', 'shap_metadata', 'human'): 
        assert value in code
