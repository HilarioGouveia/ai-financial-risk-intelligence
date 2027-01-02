"""T12.2-C: polished multipage UI, retaining the v0.2 agent contract."""
import json
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from src.credit_analyst_agent import CreditRiskAnalystAgent
from src.credit_audit import AuditStore
from src.credit_monitoring import summarize

st.set_page_config(page_title='AI Credit Decisioning Copilot', page_icon=':material/account_balance:', layout='wide')
st.markdown('''<style>
[data-testid="stAppViewContainer"]{background:#0B1220;color:#F8FAFC}
[data-testid="stSidebar"]{background:#101B30;border-right:1px solid #355073}
[data-testid="stSidebarNav"] a[aria-current="page"]{background:#1D4ED8!important;border-radius:9px;color:white!important}
.block-container{max-width:1240px;padding-top:1.4rem;padding-bottom:3rem}
.t12hero{background:linear-gradient(110deg,#23416b,#12213b);padding:22px 28px;border-radius:16px;border:1px solid #355073;margin-bottom:22px}
.t12hero h1{color:#F8FAFC;font-size:clamp(1.4rem,2.5vw,2rem);margin:0}.t12hero p{color:#B9C7DD;margin:8px 0 0}
.t12card{background:#192842;border:1px solid #355073;border-radius:13px;padding:17px;min-height:120px}
.t12label{font-size:.82rem;color:#B9C7DD}.t12value{font-size:clamp(1.05rem,1.7vw,1.65rem);font-weight:750;margin-top:12px;overflow-wrap:anywhere}
.t12blue{color:#93C5FD}.t12green{color:#4ADE80}.t12yellow{color:#FBBF24}.t12red{color:#FB7185}
.t12footer{color:#94A3B8;border-top:1px solid #355073;padding-top:12px;margin-top:30px;font-size:.8rem}
@media(max-width:650px){.t12hero{padding:16px}.block-container{padding-left:1rem;padding-right:1rem}}
</style>''', unsafe_allow_html=True)


def card(label, value, tone='blue'):
    from html import escape
    st.markdown(f'<div class="t12card"><div class="t12label">{escape(str(label))}</div><div class="t12value t12{tone}">{escape(str(value))}</div></div>',unsafe_allow_html=True)


def form():
    with st.form('credit_application'):
        a,b,c=st.columns(3)
        with a:
            age=st.number_input('Idade (anos)',18,80,30)
            income=st.number_input('Renda anual',min_value=1.0,value=55000.0)
            home=st.selectbox('Moradia',['RENT','OWN','MORTGAGE','OTHER'])
            employment=st.number_input('Tempo de emprego (anos)',0.0,65.0,5.0)
        with b:
            amount=st.number_input('Valor do empréstimo',min_value=1.0,value=10000.0)
            interest=st.number_input('Taxa de juros (%)',0.01,100.0,10.5)
            intent=st.selectbox('Finalidade',['EDUCATION','MEDICAL','VENTURE','PERSONAL','DEBTCONSOLIDATION','HOMEIMPROVEMENT'])
        with c:
            grade=st.selectbox('Classificação de crédito',list('ABCDEFG'),index=1)
            previous=st.selectbox('Inadimplência anterior',['N','Y'])
            history=st.number_input('Histórico de crédito (anos)',0,66,5)
        submitted=st.form_submit_button('Analisar solicitação',type='primary',icon=':material/analytics:')
    if not submitted: return None
    return {'person_age':age,'person_income':income,'person_home_ownership':home,'person_emp_length':employment,
            'loan_intent':intent,'loan_grade':grade,'loan_amnt':amount,'loan_int_rate':interest,
            'cb_person_default_on_file':previous,'cb_person_cred_hist_length':history}


def report_view(r):
    st.success('Análise concluída e contratos validados.',icon=':material/check_circle:')
    st.subheader('Resumo executivo')
    cols=st.columns(4,gap='small')
    label=r.get('risk_label') or 'Não informado'
    rec=r['recommendation']
    if r.get('human_review_required') is not True: st.error('Revisão humana não validada.'); return
    tones=['blue','green' if label=='baixo_risco' else 'red' if label=='alto_risco' else 'yellow',
           'yellow' if rec=='revisao_manual' else 'green' if 'aprov' in rec else 'red','red']
    values=[('Probabilidade calibrada',f"{r['probability_default']:.2%}"),('Classificação do modelo',label.replace('_',' ').title()),
            ('Recomendação da política',rec.replace('_',' ').title()),('Revisão humana','Obrigatória')]
    for col,(title,value),tone in zip(cols,values,tones):
        with col: card(title,value,tone)
    left,right=st.columns(2,gap='medium')
    with left:
        with st.container(border=True):
            st.subheader('Justificativas',divider='blue')
            st.write(', '.join(r.get('reason_codes',[])) or 'Não informadas')
            st.caption(f"Política: {r.get('policy_id')} | versão: {r.get('policy_version')}")
    with right:
        with st.container(border=True):
            st.subheader('Informações do modelo',divider='blue')
            st.write(r['model_version']);st.caption(f"Relatório: {r['report_id']}")
            st.caption(r['generated_at_utc'])
    with st.container(border=True):
        st.subheader('Fatores SHAP da árvore original',divider='blue')
        factors=r.get('shap_factors_tree',[])
        if factors:
            import altair as alt
            rows=sorted(factors,key=lambda x:abs(x['shap_value']),reverse=True)
            df=pd.DataFrame(rows)
            bound=max(df['shap_value'].abs().max()*1.3,.01)
            chart=alt.Chart(df).mark_bar(size=23).encode(
                y=alt.Y('feature:N',sort=df['feature'].tolist(),title=None),
                x=alt.X('shap_value:Q',scale=alt.Scale(domain=[-bound,bound]),title='Contribuição SHAP'),
                color=alt.Color('direction:N',scale=alt.Scale(domain=['aumenta_risco','reduz_risco','neutro'],range=['#EF4444','#3B82F6','#94A3B8']),title='Direção'),
                tooltip=['feature:N',alt.Tooltip('shap_value:Q',format='+.5f'),'direction:N']).properties(height=max(230,len(df)*45))
            st.altair_chart(chart,width='stretch')
            st.dataframe(df,hide_index=True,width='stretch')
        else: st.info('Sem contribuições SHAP disponíveis.')
    with st.expander('Metadados da explicação',expanded=False,icon=':material/info:'):
        meta=r.get('shap_metadata') or {}
        def fmt(v): return f'{v:.2%}' if isinstance(v,(int,float)) and not isinstance(v,bool) else 'Não informado'
        a,b,c,d=st.columns(4)
        a.metric('Espaço SHAP',meta.get('shap_output_space','Não informado'))
        b.metric('Valor-base',fmt(meta.get('shap_base_value')))
        c.metric('Árvore original',fmt(meta.get('uncalibrated_tree_probability')))
        d.metric('Calibrada',fmt(r.get('probability_default')))
        st.caption(meta.get('explanation_note','SHAP explica a árvore, não a calibração isotônica.'))
        for limitation in r.get('limitations',[]):st.caption('• '+limitation)
    st.warning('Revisão humana obrigatória. Não há aprovação ou recusa automática.',icon=':material/gavel:')
    st.download_button('Exportar relatório JSON',json.dumps(r,ensure_ascii=False,indent=2),file_name='relatorio_analista.json',mime='application/json',icon=':material/download:')


def simulation():
    st.header('Simulação de Crédito')
    st.warning('MVP demonstrativo. Não utilizar para concessão real.')
    if st.session_state.get('t122c_report'):
        if st.button('Nova análise',icon=':material/restart_alt:'):
            st.session_state.pop('t122c_report',None);st.rerun()
    with st.expander('Dados da solicitação',expanded=not bool(st.session_state.get('t122c_report'))):
        applicant=form()
    if applicant is not None:
        st.session_state.pop('t122c_report',None)
        try:
            with st.spinner('Consultando scoring, decisão e SHAP...'):
                st.session_state['t122c_report']=CreditRiskAnalystAgent().analyze(applicant)
        except httpx.HTTPStatusError as exc:
            st.error(f'API respondeu HTTP {exc.response.status_code} em {exc.request.url.path}. Revise os limites e contratos.')
        except Exception as exc: st.error(f'Falha ao gerar relatório: {type(exc).__name__}. Confira a API.')
    if st.session_state.get('t122c_report'):report_view(st.session_state['t122c_report'])


def analyst():
    st.header('Relatório do Analista')
    if st.session_state.get('t122c_report'):report_view(st.session_state['t122c_report'])
    else:
        st.info('Gere uma análise na página Simulação de Crédito.',icon=':material/description:')
        if st.button('Ir para simulação',icon=':material/arrow_forward:'):st.switch_page(sim_page)


def monitoring():
    st.header('Monitoramento operacional')
    hours=st.selectbox('Janela (horas)',[1,6,24,72,168,720],index=2)
    try:
        data=summarize(hours=hours);a,b,c,d=st.columns(4)
        a.metric('Requisições',data['total']);b.metric('Erros HTTP',data['errors'])
        c.metric('Taxa de erros',f"{data['error_rate_pct']:.2f}%")
        d.metric('P95',f"{data['p95_ms']:.2f} ms" if data['p95_ms'] is not None else 'N/D')
        st.dataframe(pd.DataFrame(data['by_endpoint']),hide_index=True,width='stretch')
        if data['by_hour']:st.line_chart(pd.DataFrame(data['by_hour']),x='hour_utc',y='requests')
    except Exception as exc:st.error(f'Falha no monitoramento: {type(exc).__name__}')


def audit():
    st.header('Auditoria');st.caption('Metadados operacionais, sem dados financeiros brutos.')
    try:st.dataframe(pd.DataFrame(AuditStore().list_recent(50)),hide_index=True,width='stretch')
    except Exception as exc:st.error(f'Falha na auditoria: {type(exc).__name__}')


def about():
    st.header('Sobre');st.write('AI Credit Decisioning Copilot | Analyst Agent v0.2')
    st.info('MVP local sem autenticação ou homologação para decisões reais.')

sim_page=st.Page(simulation,title='Simulação de Crédito',icon=':material/account_balance:',url_path='simulacao',default=True)
pages=[sim_page,st.Page(analyst,title='Relatório do Analista',icon=':material/description:',url_path='relatorio'),
       st.Page(monitoring,title='Monitoramento',icon=':material/monitoring:',url_path='monitoramento'),
       st.Page(audit,title='Auditoria',icon=':material/history:',url_path='auditoria'),
       st.Page(about,title='Sobre',icon=':material/info:',url_path='sobre')]
with st.sidebar:
    st.markdown('### :material/account_balance: AI Credit')
    st.caption('Decisioning Copilot | MVP local')
page=st.navigation(pages,position='sidebar')
st.markdown('<div class="t12hero"><h1>AI Credit Decisioning Copilot</h1><p>Credit Scoring · Decision Engine · SHAP · Analyst Agent v0.2</p></div>',unsafe_allow_html=True)
page.run()
st.markdown('<div class="t12footer">AI Credit Decisioning Copilot · MVP demonstrativo · Revisão humana obrigatória · Uso local</div>',unsafe_allow_html=True)
