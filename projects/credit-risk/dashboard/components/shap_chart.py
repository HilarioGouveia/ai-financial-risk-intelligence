"""Diverging SHAP chart for the uncalibrated tree's output space."""
import math
import altair as alt
import pandas as pd
import streamlit as st


def shap_frame(factors):
    """Validate and sort by absolute magnitude, preserving signed SHAP values."""
    rows = []
    for factor in factors:
        feature = factor.get('feature')
        raw = factor.get('shap_value')
        direction = factor.get('direction')
        if not isinstance(feature, str) or not feature:
            raise ValueError('SHAP feature missing')
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
            raise ValueError('Invalid SHAP value')
        if direction not in ('aumenta_risco', 'reduz_risco', 'neutro'):
            raise ValueError('Invalid SHAP direction')
        if (raw > 0 and direction != 'aumenta_risco') or (raw < 0 and direction != 'reduz_risco') or (raw == 0 and direction != 'neutro'):
            raise ValueError('SHAP direction inconsistent with sign')
        rows.append({'feature': feature, 'shap_value': float(raw),
                     'direction': direction, 'abs_value': abs(raw),
                     'label': f'{raw:+.4f}'})
    rows.sort(key=lambda row: row['abs_value'], reverse=True)
    return pd.DataFrame(rows, columns=['feature', 'shap_value', 'direction', 'abs_value', 'label'])


def make_shap_chart(factors):
    df = shap_frame(factors)
    if df.empty:
        return None
    order = df['feature'].tolist()
    bound = max(df['abs_value'].max() * 1.28, 0.01)
    base = alt.Chart(df).encode(
        y=alt.Y('feature:N', sort=order, title=None, axis=alt.Axis(labelLimit=240, labelColor='#E5EEFC')),
        tooltip=[alt.Tooltip('feature:N', title='Variável'),
                 alt.Tooltip('shap_value:Q', format='+.6f', title='Contribuição SHAP'),
                 alt.Tooltip('direction:N', title='Direção')],
    )
    bars = base.mark_bar(size=23, cornerRadiusEnd=4).encode(
        x=alt.X('shap_value:Q', scale=alt.Scale(domain=[-bound, bound]),
                title='Contribuição SHAP na saída da árvore',
                axis=alt.Axis(labelColor='#C8D6EA', titleColor='#C8D6EA')),
        color=alt.Color('direction:N',
                        scale=alt.Scale(domain=['aumenta_risco', 'reduz_risco', 'neutro'],
                                        range=['#EF4444', '#3B82F6', '#94A3B8']),
                        legend=alt.Legend(title='Efeito local', labelColor='#D8E5F7', titleColor='#D8E5F7')),
    )
    labels = base.mark_text(fontSize=11, fontWeight='bold', color='#F8FAFC', baseline='middle', dx=5).encode(
        x=alt.X('shap_value:Q'), text='label:N',
    )
    zero = alt.Chart(pd.DataFrame({'zero': [0]})).mark_rule(color='#CBD5E1', strokeWidth=1).encode(x='zero:Q')
    return (bars + zero + labels).properties(height=max(230, 48 * len(df)), background='#192842').configure_view(stroke=None)


def render_shap_chart(factors):
    chart = make_shap_chart(factors)
    if chart is None:
        st.info('Sem contribuições SHAP disponíveis.')
        return
    st.altair_chart(chart, width='stretch')
    st.caption('Vermelho: aumenta a previsão da árvore. Azul: reduz. SHAP não representa causalidade nem explica diretamente a calibração isotônica.')
