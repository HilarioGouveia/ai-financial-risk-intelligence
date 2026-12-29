"""T11: dashboard de demonstração, somente via API HTTP local."""
import pandas as pd
import streamlit as st
from api_client import CreditAPIClient, DashboardAPIError

st.set_page_config(page_title='AI Credit Decisioning Copilot', page_icon='📊', layout='wide')
st.title('AI Credit Decisioning Copilot')
st.caption('MVP demonstrativo | Machine Learning + políticas de crédito + SHAP')
st.warning('Não utilizar para concessão real. As políticas são ilustrativas e todas as decisões exigem revisão humana.')

client = CreditAPIClient()
with st.sidebar:
    st.subheader('Serviço local')
    st.code(client.base_url)
    if st.button('Verificar conexão'):
        try:
            st.success(f"API: {client.health().get('status', 'desconhecido')}")
            info = client.model_info()
            st.write('Modelo:', info.get('model_version', 'não informado'))
        except DashboardAPIError as exc:
            st.error(str(exc))
    st.caption('Execute o FastAPI em 127.0.0.1:8000 antes de analisar.')

st.subheader('1. Dados da solicitação')
with st.form('credit_application', clear_on_submit=False):
    a, b, c = st.columns(3)
    with a:
        age = st.number_input('Idade (anos)', min_value=18, max_value=80, value=30)
        income = st.number_input('Renda anual', min_value=1.0, value=55000.0, step=1000.0)
        home = st.selectbox('Moradia', ['RENT','OWN','MORTGAGE','OTHER'])
        employment = st.number_input('Tempo de emprego (anos)', min_value=0.0, max_value=65.0, value=5.0)
    with b:
        loan = st.number_input('Valor do empréstimo', min_value=1.0, value=10000.0, step=500.0)
        interest = st.number_input('Taxa de juros (%)', min_value=0.01, max_value=100.0, value=10.5)
        intent = st.selectbox('Finalidade', ['EDUCATION','PERSONAL','MEDICAL','VENTURE','DEBTCONSOLIDATION','HOMEIMPROVEMENT'])
    with c:
        grade = st.selectbox('Classificação de crédito', list('ABCDEFG'), index=1)
        previous = st.selectbox('Inadimplência anterior', ['N','Y'])
        history = st.number_input('Histórico de crédito (anos)', min_value=0, max_value=66, value=5)
    submit = st.form_submit_button('Analisar solicitação', type='primary')

if submit:
    payload = {
        'person_age': int(age), 'person_income': float(income),
        'person_home_ownership': home, 'person_emp_length': float(employment),
        'loan_intent': intent, 'loan_grade': grade, 'loan_amnt': float(loan),
        'loan_int_rate': float(interest), 'cb_person_default_on_file': previous,
        'cb_person_cred_hist_length': int(history),
    }
    try:
        with st.spinner('Consultando serviços de risco...'):
            st.session_state['credit_analysis'] = client.analyze(payload)
    except DashboardAPIError as exc:
        st.session_state.pop('credit_analysis', None)
        st.error(str(exc))

if 'credit_analysis' in st.session_state:
    data = st.session_state['credit_analysis']
    score, decision = data['score'], data['decision']
    st.divider()
    st.subheader('2. Credit Scoring')
    c1, c2, c3 = st.columns(3)
    c1.metric('Probabilidade de inadimplência', f"{float(score['probability_default']):.2%}")
    c2.metric('Classificação técnica', score['label_at_threshold'].replace('_',' ').title())
    c3.metric('Limiar técnico', f"{float(score['threshold']):.0%}")
    st.caption(f"Modelo: {score['model_version']} | Probabilidade calibrada, não decisão automática.")

    st.subheader('3. Recomendação do Decision Engine')
    recommendation = decision['recommendation'].replace('_', ' ').title()
    if decision['recommendation'] == 'aprovacao_recomendada':
        st.success(recommendation)
    elif decision['recommendation'] == 'recusa_recomendada':
        st.error(recommendation)
    else:
        st.warning(recommendation)
    st.write('Regras acionadas:', ', '.join(decision['reason_codes']))
    st.caption(f"Política: {decision['policy_id']} v{decision['policy_version']} | Revisão humana obrigatória: {decision['human_review_required']}")

    st.subheader('4. Explicabilidade do modelo')
    explanation = data['explanation']
    if explanation is None:
        st.warning('Explicação SHAP indisponível: ' + (data['explanation_error'] or 'sem detalhes'))
    else:
        st.info('As contribuições SHAP explicam a árvore ANTES da calibração isotônica. Não são efeitos causais nem justificativas da política.')
        e1, e2 = st.columns(2)
        e1.metric('Probabilidade da árvore', f"{float(explanation['uncalibrated_tree_probability']):.2%}")
        e2.metric('Valor-base SHAP', f"{float(explanation['shap_base_value']):.2%}")
        rows = explanation['shap_contributions']
        if rows:
            frame = pd.DataFrame(rows).rename(columns={
                'feature':'Variável', 'shap_value':'Contribuição SHAP', 'direction':'Direção'
            })
            st.bar_chart(frame.set_index('Variável')['Contribuição SHAP'], horizontal=True)
            st.dataframe(frame, hide_index=True, use_container_width=True)
        st.caption(explanation['explanation_note'])
    st.caption('Este painel não registra decisões finais nem histórico de solicitações.')
else:
    st.info('Preencha o formulário e clique em “Analisar solicitação” para consultar a API.')
