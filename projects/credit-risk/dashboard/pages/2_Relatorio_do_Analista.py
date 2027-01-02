"""Streamlit page for deterministic Credit Risk Analyst Agent v0.2."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import httpx

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.credit_analyst_agent import AgentContractError, CreditRiskAnalystAgent

st.set_page_config(page_title='Relatório do Analista', layout='wide')
st.title('Relatório do Analista')
st.caption('Credit Risk Analyst Agent v0.2 | relatório determinístico fundamentado nos serviços FastAPI')
st.warning('MVP demonstrativo. Não utilizar para concessão real. Revisão humana obrigatória.')

# Do not cache applicant details or persist reports to disk.
with st.form('analyst_request'):
    st.subheader('Dados da solicitação')
    a, b, c = st.columns(3)
    with a:
        age = st.number_input('Idade (anos)', min_value=18, max_value=80, value=30)
        income = st.number_input('Renda anual', min_value=1.0, value=55000.0)
        home = st.selectbox('Moradia', ['RENT', 'OWN', 'MORTGAGE', 'OTHER'])
        emp = st.number_input('Tempo de emprego (anos)', min_value=0.0, max_value=65.0, value=5.0)
    with b:
        amount = st.number_input('Valor do empréstimo', min_value=1.0, value=10000.0)
        rate = st.number_input('Taxa de juros (%)', min_value=0.01, max_value=100.0, value=10.5)
        intent = st.selectbox('Finalidade', ['EDUCATION', 'MEDICAL', 'VENTURE', 'PERSONAL', 'DEBTCONSOLIDATION', 'HOMEIMPROVEMENT'])
    with c:
        grade = st.selectbox('Classificação de crédito', list('ABCDEFG'), index=1)
        previous = st.selectbox('Inadimplência anterior', ['N', 'Y'])
        history = st.number_input('Histórico de crédito (anos)', min_value=0, max_value=66, value=5)
    submitted = st.form_submit_button('Gerar relatório do analista', type='primary')

if submitted:
    applicant = {
        'person_age': int(age), 'person_income': float(income),
        'person_home_ownership': home, 'person_emp_length': float(emp),
        'loan_intent': intent, 'loan_grade': grade, 'loan_amnt': float(amount),
        'loan_int_rate': float(rate),
        'cb_person_default_on_file': previous, 'cb_person_cred_hist_length': int(history),
    }
    try:
        with st.spinner('Consultando scoring, política e SHAP...'):
            report = CreditRiskAnalystAgent().analyze(applicant)
        # Only keep the structured, non-applicant report for the current session.
        st.session_state['analyst_report_v02'] = report
    except (AgentContractError, httpx.HTTPError, ValueError, KeyError) as exc:
        st.session_state.pop('analyst_report_v02', None)
        st.error(f'Não foi possível gerar o relatório: {type(exc).__name__}. Confira a API e os contratos.')

report = st.session_state.get('analyst_report_v02')
if report:
    st.success('Relatório composto após validação dos três serviços.')
    st.subheader('Resumo executivo')
    x, y, z = st.columns(3)
    x.metric('Probabilidade de inadimplência', f"{report['probability_default']:.2%}")
    y.metric('Classificação', str(report.get('risk_label') or 'Não informada'))
    z.metric('Recomendação', report['recommendation'])
    st.write(report['summary'])
    st.error('Revisão humana obrigatória. A recomendação não é uma decisão automática.')
    st.subheader('Justificativas da política')
    st.write(', '.join(report['reason_codes']) if report['reason_codes'] else 'Não informadas')
    st.subheader('Principais contribuições SHAP (árvore original)')
    factors = report['shap_factors_tree']
    if factors:
        frame = pd.DataFrame(factors)
        st.dataframe(frame, hide_index=True, width='stretch')
        st.bar_chart(frame.set_index('feature')['shap_value'])
    else:
        st.info('A API não retornou contribuições para exibição.')
    with st.expander('Metadados e limitações', expanded=True):
        st.write('Modelo:', report.get('model_version'))
        st.write('Política:', report.get('policy_id'), report.get('policy_version'))
        st.write('ID do relatório:', report.get('report_id'))
        st.json(report.get('shap_metadata', {}))
        for limitation in report['limitations']:
            st.caption('• ' + limitation)
    st.download_button('Baixar relatório JSON',
                       data=__import__('json').dumps(report, ensure_ascii=False, indent=2),
                       file_name='relatorio_analista.json', mime='application/json')
