"""T12.1: native multipage navigation and consistent Streamlit design system."""
import json
import sys
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.credit_analyst_agent import CreditRiskAnalystAgent
from src.credit_monitoring import summarize
from src.credit_audit import AuditStore
from dashboard.components.theme import apply_theme, sidebar_brand
from dashboard.components.metric_cards import executive_cards
from dashboard.components.shap_chart import render_shap_chart
from dashboard.components.report_metadata import render_explanation_metadata

st.set_page_config(page_title='AI Credit Decisioning Copilot', page_icon=':material/account_balance:', layout='wide')
apply_theme()


def request_form():
    with st.form('t121_credit_request'):
        st.subheader('Dados da solicitação')
        a, b, c = st.columns(3)
        with a:
            age = st.number_input('Idade (anos)', 18, 80, 30)
            income = st.number_input('Renda anual', min_value=1.0, value=55000.0)
            home = st.selectbox('Moradia', ['RENT','OWN','MORTGAGE','OTHER'])
            employment = st.number_input('Tempo de emprego (anos)', 0.0, 65.0, 5.0)
        with b:
            amount = st.number_input('Valor do empréstimo', min_value=1.0, value=10000.0)
            rate = st.number_input('Taxa de juros (%)', 0.01, 100.0, 10.5)
            intent = st.selectbox('Finalidade', ['EDUCATION','MEDICAL','VENTURE','PERSONAL','DEBTCONSOLIDATION','HOMEIMPROVEMENT'])
        with c:
            grade = st.selectbox('Classificação de crédito', list('ABCDEFG'), index=1)
            previous = st.selectbox('Inadimplência anterior', ['N','Y'])
            history = st.number_input('Histórico de crédito (anos)', 0, 66, 5)
        submit = st.form_submit_button('Gerar análise', type='primary', icon=':material/analytics:')
    if not submit:
        return None
    return {'person_age': int(age), 'person_income': float(income),
            'person_home_ownership': home, 'person_emp_length': float(employment),
            'loan_intent': intent, 'loan_grade': grade, 'loan_amnt': float(amount),
            'loan_int_rate': float(rate),
            'cb_person_default_on_file': previous, 'cb_person_cred_hist_length': int(history)}


def show_report(report):
    st.success('Análise concluída e contratos validados.', icon=':material/check_circle:')
    st.subheader('Resumo executivo')
    executive_cards(report)
    left, right = st.columns(2, gap='medium')
    with left:
        with st.container(border=True):
            st.subheader('Justificativas da política', divider='blue')
            st.write(', '.join(report['reason_codes']) or 'Não informadas')
            st.caption(f"Política: {report.get('policy_id')} · versão {report.get('policy_version')}")
    with right:
        with st.container(border=True):
            st.subheader('Informações do modelo', divider='blue')
            st.write(report['model_version'])
            st.caption(f"Relatório: {report['report_id']}")
            st.caption(report['generated_at_utc'])
    with st.container(border=True):
        st.subheader('Principais fatores SHAP', divider='blue')
        render_shap_chart(report['shap_factors_tree'])
    with st.expander('Metadados da explicação', expanded=True, icon=':material/info:'):
        render_explanation_metadata(report)
    st.warning('Revisão humana obrigatória. Não é uma decisão automática de crédito.', icon=':material/gavel:')
    st.download_button('Exportar relatório JSON', json.dumps(report, ensure_ascii=False, indent=2),
                       file_name='relatorio_analista.json', mime='application/json', icon=':material/download:')


def simulation():
    st.header('Simulação de Crédito')
    st.warning('Políticas demonstrativas. Não utilizar para concessão real.')
    with st.expander('Dados da solicitação', expanded=not bool(st.session_state.get('t121_report'))):
        applicant = request_form()
    if applicant:
        st.session_state.pop('t121_report', None)
        try:
            with st.spinner('Consultando scoring, decisão e explicabilidade...'):
                st.session_state['t121_report'] = CreditRiskAnalystAgent().analyze(applicant)
        except httpx.HTTPStatusError as exc:
            st.error(f'API respondeu HTTP {exc.response.status_code} em {exc.request.url.path}. Revise os limites e contratos.')
        except Exception as exc:
            st.error(f'Falha na análise: {type(exc).__name__}. Verifique API e contratos.')
    if st.session_state.get('t121_report'):
        show_report(st.session_state['t121_report'])


def analyst():
    st.header('Relatório do Analista')
    if st.session_state.get('t121_report'):
        show_report(st.session_state['t121_report'])
    else:
        st.info('Gere uma análise em Simulação de Crédito para consultar o relatório.', icon=':material/description:')
        if st.button('Ir para simulação', icon=':material/arrow_forward:'):
            st.switch_page(st.session_state['t121_sim_page'])


def monitoring():
    st.header('Monitoramento operacional')
    hours = st.selectbox('Janela (horas)', [1, 6, 24, 72, 168, 720], index=2)
    try:
        data = summarize(hours=hours)
        a, b, c, d = st.columns(4, border=True)
        a.metric('Requisições', data['total']); b.metric('Erros HTTP', data['errors'])
        c.metric('Taxa de erros', f"{data['error_rate_pct']:.2f}%")
        d.metric('P95', f"{data['p95_ms']:.2f} ms" if data['p95_ms'] is not None else 'N/D')
        st.dataframe(pd.DataFrame(data['by_endpoint']), hide_index=True, width='stretch')
        if data['by_hour']:
            st.line_chart(pd.DataFrame(data['by_hour']), x='hour_utc', y='requests')
    except Exception as exc:
        st.error(f'Erro ao consultar métricas: {type(exc).__name__}')


def audit():
    st.header('Auditoria')
    st.caption('Registros operacionais sem dados brutos do solicitante.')
    try:
        st.dataframe(pd.DataFrame(AuditStore().list_recent(50)), hide_index=True, width='stretch')
    except Exception as exc:
        st.error(f'Erro ao consultar auditoria: {type(exc).__name__}')


def about():
    st.header('Sobre')
    st.write('AI Credit Decisioning Copilot | Credit Risk Analyst Agent v0.2')
    st.info('MVP local sem autenticação. Não homologado para decisões reais de crédito.')


sim_page = st.Page(simulation, title='Simulação de Crédito', icon=':material/account_balance:', url_path='simulacao', default=True)
st.session_state['t121_sim_page'] = sim_page
pages = [sim_page,
         st.Page(analyst, title='Relatório do Analista', icon=':material/description:', url_path='relatorio'),
         st.Page(monitoring, title='Monitoramento', icon=':material/monitoring:', url_path='monitoramento'),
         st.Page(audit, title='Auditoria', icon=':material/history:', url_path='auditoria'),
         st.Page(about, title='Sobre', icon=':material/info:', url_path='sobre')]
sidebar_brand()
page = st.navigation(pages, position='sidebar')
st.markdown('<div class="t121-hero"><h1>AI Credit Decisioning Copilot</h1><p>Credit Scoring · Decision Engine · SHAP · Analyst Agent v0.2</p></div>', unsafe_allow_html=True)
page.run()
