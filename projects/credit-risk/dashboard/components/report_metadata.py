"""Present SHAP metadata without inventing missing fields."""
import math
import streamlit as st


def _percent(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return 'Não informado'
    return f'{value:.2%}'


def render_explanation_metadata(report):
    meta = report.get('shap_metadata') or {}
    st.markdown('**Metadados da explicação**')
    a, b, c, d = st.columns(4)
    a.metric('Espaço SHAP', str(meta.get('shap_output_space') or meta.get('shap_space') or 'Não informado'))
    b.metric('Valor-base SHAP', _percent(meta.get('shap_base_value')))
    c.metric('Prob. árvore original', _percent(meta.get('uncalibrated_tree_probability')))
    d.metric('Prob. calibrada', _percent(report.get('probability_default')))
    note = meta.get('explanation_note') or meta.get('shap_note') or meta.get('note')
    if note:
        st.caption(str(note))
    st.caption('Os valores SHAP são da árvore original. Não devem ser somados diretamente à probabilidade calibrada.')
    for limitation in report.get('limitations', []):
        st.caption('• ' + str(limitation))
