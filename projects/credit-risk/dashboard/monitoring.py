"""Local-only Streamlit monitoring dashboard; do not expose publicly."""
import sys
from pathlib import Path

import streamlit as st
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.credit_monitoring import summarize

st.set_page_config(page_title='Credit Risk | Monitoramento', layout='wide')
st.title('Monitoramento | Credit Risk')
st.caption('Métricas operacionais a partir do SQLite de auditoria. Horários em UTC.')
st.warning('Uso local: esta interface não possui autenticação. Não exponha na internet.')
hours = st.selectbox('Período', [1, 6, 24, 72, 168, 720], index=2, format_func=lambda h: f'Últimas {h} horas')
if st.button('Atualizar indicadores'):
    st.rerun()
try:
    data = summarize(hours=hours)
except Exception as exc:
    st.error(f'Falha ao consultar auditoria: {type(exc).__name__}')
    st.stop()
a, b, c, d = st.columns(4)
a.metric('Requisições', data['total'])
b.metric('Erros HTTP', data['errors'])
c.metric('Taxa de erros', f"{data['error_rate_pct']:.2f}%")
d.metric('Latência P95', f"{data['p95_ms']:.2f} ms" if data['p95_ms'] is not None else 'N/D')
st.subheader('Latência geral')
st.write({'Média (ms)': data['avg_ms'], 'P50 (ms)': data['p50_ms'], 'P95 (ms)': data['p95_ms']})
st.subheader('Por endpoint')
st.dataframe(pd.DataFrame(data['by_endpoint']), hide_index=True, width='stretch')
st.subheader('Volume por hora (UTC)')
if data['by_hour']:
    st.line_chart(pd.DataFrame(data['by_hour']), x='hour_utc', y='requests')
else:
    st.info('Sem eventos na janela selecionada.')
st.caption('Taxa de erro = respostas HTTP >= 400 / total. Percentis por interpolação linear.')
