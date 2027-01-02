"""T12: unified local Streamlit interface for the Credit Decisioning MVP."""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.credit_analyst_agent import CreditRiskAnalystAgent
from src.credit_monitoring import summarize
from src.credit_audit import AuditStore

st.set_page_config(page_title='AI Credit Decisioning Copilot', page_icon='📊', layout='wide', initial_sidebar_state='expanded')
st.markdown('''<style>
[data-testid="stAppViewContainer"]{background:linear-gradient(145deg,#101b30,#0b1220 65%);color:#eef4ff}
[data-testid="stSidebar"]{background:#101b30;border-right:1px solid #304563}
.block-container{max-width:1280px;padding-top:2rem}
.hero{background:linear-gradient(105deg,#1a365b,#17253d);padding:22px 28px;border-radius:16px;border:1px solid #35557c;margin-bottom:20px}
.hero h1{font-size:2rem;margin:0;color:#fff}.hero p{color:#b9cbe5;margin:8px 0 0}
.card{background:#192842;border:1px solid #355073;border-radius:14px;padding:17px 20px;margin:10px 0}
.card h3{margin:0 0 8px;color:#e7efff;font-size:1.1rem}
.badge{display:inline-block;padding:6px 12px;border-radius:9px;font-weight:700;background:#374d70;color:#fff}
.good{background:#174f3a;color:#bdf6d1}.warn{background:#69511a;color:#ffecae}.danger{background:#652f40;color:#ffd0d8}
.small{font-size:.86rem;color:#b7c6de}
</style>''', unsafe_allow_html=True)

with st.sidebar:
    st.title('📊 AI Credit')
    st.caption('Decisioning Copilot | MVP')
    section = st.radio('Navegação', ['🏠 Simulação de Crédito', '📋 Relatório do Analista', '📊 Monitoramento', '🗂️ Auditoria', 'ℹ️ Sobre'], label_visibility='collapsed')
    st.divider()
    st.caption('Serviço local: http://127.0.0.1:8000')
    st.caption('Sem autenticação. Não exponha publicamente.')

st.markdown('<div class="hero"><h1>AI Credit Decisioning Copilot</h1><p>Credit Scoring · Políticas · Explainable AI · Relatórios auditáveis</p></div>', unsafe_allow_html=True)


def request_form():
    with st.form('credit_t12'):
        st.subheader('Dados da solicitação')
        c1, c2, c3 = st.columns(3)
        with c1:
            age = st.number_input('Idade (anos)', 18, 80, 30)
            income = st.number_input('Renda anual', min_value=1.0, value=55000.0)
            home = st.selectbox('Moradia', ['RENT','OWN','MORTGAGE','OTHER'])
            employment = st.number_input('Tempo de emprego (anos)', 0.0, 65.0, 5.0)
        with c2:
            amount = st.number_input('Valor do empréstimo', min_value=1.0, value=10000.0)
            interest = st.number_input('Taxa de juros (%)', 0.01, 100.0, 10.5)
            intent = st.selectbox('Finalidade', ['EDUCATION','MEDICAL','VENTURE','PERSONAL','DEBTCONSOLIDATION','HOMEIMPROVEMENT'])
        with c3:
            grade = st.selectbox('Classificação de crédito', list('ABCDEFG'), index=1)
            previous = st.selectbox('Inadimplência anterior', ['N','Y'])
            history = st.number_input('Histórico de crédito (anos)', 0, 66, 5)
        submitted = st.form_submit_button('Analisar solicitação', type='primary')
    if submitted:
        return {'person_age': int(age), 'person_income': float(income),
                'person_home_ownership': home, 'person_emp_length': float(employment),
                'loan_intent': intent, 'loan_grade': grade, 'loan_amnt': float(amount),
                'loan_int_rate': float(interest),
                'cb_person_default_on_file': previous, 'cb_person_cred_hist_length': int(history)}
    return None


def report_view(report):
    st.success('Análise concluída. Resultados consistentes entre os serviços.')
    st.subheader('Resumo executivo')
    cols = st.columns(4)
    cols[0].metric('Probabilidade de inadimplência', f"{report['probability_default']:.2%}")
    cols[1].metric('Classificação de risco', report.get('risk_label') or 'Não informada')
    cols[2].metric('Recomendação', report['recommendation'].replace('_',' ').title())
    cols[3].metric('Revisão humana', 'Obrigatória')
    left, right = st.columns(2)
    with left:
        st.markdown('<div class="card"><h3>Justificativas da política</h3></div>', unsafe_allow_html=True)
        for reason in report['reason_codes']:
            st.write('•', reason)
        st.caption(f"Política: {report.get('policy_id') or 'N/D'} · versão: {report.get('policy_version') or 'N/D'}")
    with right:
        st.markdown('<div class="card"><h3>Informações do modelo</h3></div>', unsafe_allow_html=True)
        st.write('Modelo:', report['model_version'])
        st.write('Relatório:', report['report_id'])
        st.caption(report['generated_at_utc'])
    st.subheader('Principais fatores SHAP (árvore original)')
    factors = report['shap_factors_tree']
    if factors:
        df = pd.DataFrame(factors)
        st.bar_chart(df.set_index('feature')['shap_value'], horizontal=True)
        st.dataframe(df, hide_index=True, width='stretch')
    else:
        st.info('Sem fatores SHAP na resposta.')
    with st.expander('Metadados da explicação', expanded=True):
        st.json(report.get('shap_metadata', {}))
        for limitation in report['limitations']:
            st.caption('• ' + limitation)
    st.warning('Revisão humana obrigatória. Nenhuma concessão ou recusa automática é realizada.')
    st.download_button('Baixar relatório JSON', json.dumps(report, ensure_ascii=False, indent=2),
                       file_name='relatorio_analista.json', mime='application/json')

if section.startswith('🏠') or section.startswith('📋'):
    st.header('Relatório do Analista' if section.startswith('📋') else 'Simulação de Crédito')
    st.warning('MVP demonstrativo. Políticas ilustrativas. Não utilizar para concessão real.')
    with st.expander('Nova solicitação', expanded=not bool(st.session_state.get('t12_report'))):
        applicant = request_form()
    if applicant is not None:
        st.session_state.pop('t12_report', None)
        try:
            with st.spinner('Consultando scoring, decisão e SHAP...'):
                st.session_state['t12_report'] = CreditRiskAnalystAgent().analyze(applicant)
        except httpx.HTTPStatusError as exc:
            st.error(f'API respondeu HTTP {exc.response.status_code} em {exc.request.url.path}. Revise os limites e contratos.')
        except Exception as exc:
            st.error(f'Falha na análise: {type(exc).__name__}. Confira os contratos e a API local.')
    if st.session_state.get('t12_report'):
        report_view(st.session_state['t12_report'])
    elif section.startswith('📋'):
        st.info('Preencha a solicitação e gere o relatório para visualizar o resumo executivo.')
elif section.startswith('📊'):
    st.header('Monitoramento operacional')
    hours = st.selectbox('Período (horas)', [1,6,24,72,168,720], index=2)
    try:
        data = summarize(hours=hours)
        a,b,c,d = st.columns(4)
        a.metric('Requisições',data['total']); b.metric('Erros HTTP',data['errors'])
        c.metric('Taxa de erros',f"{data['error_rate_pct']:.2f}%")
        d.metric('Latência P95',f"{data['p95_ms']:.2f} ms" if data['p95_ms'] is not None else 'N/D')
        st.dataframe(pd.DataFrame(data['by_endpoint']),hide_index=True,width='stretch')
        if data['by_hour']:
            st.line_chart(pd.DataFrame(data['by_hour']),x='hour_utc',y='requests')
    except Exception as exc:
        st.error(f'Falha ao consultar monitoramento: {type(exc).__name__}')
elif section.startswith('🗂️'):
    st.header('Auditoria local')
    st.caption('Apenas metadados operacionais. Não são armazenados dados financeiros da solicitação.')
    try:
        st.dataframe(pd.DataFrame(AuditStore().list_recent(50)),hide_index=True,width='stretch')
    except Exception as exc:
        st.error(f'Falha ao consultar auditoria: {type(exc).__name__}')
else:
    st.header('Sobre')
    st.write('MVP local: FastAPI + Credit Risk Analyst Agent v0.2 + SQLite + Streamlit.')
    st.info('A aplicação não possui autenticação nem homologação para decisões reais de crédito.')
