"""Semantic executive summary cards; presentation only, no risk policy changes."""
from html import escape
import streamlit as st


def _card(label, value, tone='blue', subtitle=''):
    if tone not in ('blue', 'green', 'yellow', 'red'):
        tone = 'blue'
    st.markdown(
        f'<div class="t122-card t122-{tone}">'
        f'<div class="t122-label">{escape(str(label))}</div>'
        f'<div class="t122-value">{escape(str(value))}</div>'
        f'<div class="t122-sub">{escape(str(subtitle))}</div></div>',
        unsafe_allow_html=True,
    )


def executive_cards(report):
    probability = float(report['probability_default'])
    label = report.get('risk_label') or 'Não informada'
    recommendation = str(report['recommendation'])
    review = report.get('human_review_required')
    if review is not True:
        raise ValueError('Relatório sem revisão humana obrigatória')
    # Colors describe labels received, not newly inferred decision thresholds.
    risk_tone = 'green' if label == 'baixo_risco' else 'red' if label == 'alto_risco' else 'yellow'
    recommendation_tone = 'yellow' if recommendation == 'revisao_manual' else 'green' if 'aprov' in recommendation else 'red'
    cols = st.columns(4, gap='small')
    with cols[0]:
        _card('Probabilidade de inadimplência', f'{probability:.2%}', 'blue', 'Probabilidade calibrada')
    with cols[1]:
        _card('Classificação do modelo', label.replace('_', ' ').title(), risk_tone, 'Saída do Credit Scoring')
    with cols[2]:
        _card('Recomendação da política', recommendation.replace('_', ' ').title(), recommendation_tone, 'Não é decisão automática')
    with cols[3]:
        _card('Revisão humana', 'Obrigatória', 'red', 'Validação explícita da API')
