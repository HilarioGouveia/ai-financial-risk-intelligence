"""Local T13 dashboard using the immutable, hash-verified T05 X_dev baseline."""
import hashlib
import io
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.credit_drift import compare, DriftStore
from src.credit_drift_baseline_adapter import enrich_comparison_list
from src.credit_prediction_drift import run_with_t05
from src.credit_baseline_t05_scores import digest, predict_t05_real
from src.credit_scoring_service import DEFAULT_MODEL_PATH
from dashboard.components.baseline_approval import render_baseline_approval

BASELINE_PATH = ROOT / 'artifacts' / 'drift' / 'baseline_t05_development_v1_governance_r1.json'
MISSING_WARNING_PP = 5.0

st.set_page_config(page_title='Credit Risk | Drift', layout='wide')
st.title('Model Monitoring | T05 Feature Drift')
st.warning('MVP local, sem autenticação. Não carregue dados pessoais nem exponha esta interface publicamente.')

try:
    baseline = json.loads(BASELINE_PATH.read_text(encoding='utf-8'))
    if baseline.get('reference_partition') != 'X_dev' or baseline.get('status') != 'pending_validation':
        raise ValueError('Manifesto T05 incompatível ou fora do estado pendente.')
except Exception as exc:
    st.error(f'Não foi possível carregar o manifesto T05: {type(exc).__name__}')
    st.stop()

try:
    if digest(DEFAULT_MODEL_PATH) != baseline.get('model_artifact_sha256'):
        raise ValueError('Hash do pipeline calibrado não corresponde à baseline.')
except Exception as exc:
    st.error(f'Não foi possível verificar o artefato T05: {type(exc).__name__}')
    st.stop()

st.caption(
    f"Baseline {baseline['baseline_id']} | PSI atenção ≥ {baseline['psi_warning_threshold']:.2f} "
    f"| alerta ≥ {baseline['psi_alert_threshold']:.2f} | alerta de missingness provisório ≥ {MISSING_WARNING_PP:.1f} pp"
)
st.info('A baseline é a população de desenvolvimento X_dev e não é independente do treino. Resultados exigem revisão humana.')
st.caption('Esta tela compara as 11 features e a distribuição dos scores calibrados T05, sem persistir scores por linha.')
st.caption('Envie o X_dev original e uma amostra atual com as 11 features no contrato T05. Arquivos CSV não são persistidos.')

a, b = st.columns(2)
with a:
    reference_file = st.file_uploader('Referência T05 X_dev (CSV)', type='csv', key='ref')
with b:
    current_file = st.file_uploader('Amostra atual (CSV)', type='csv', key='cur')

if reference_file and current_file:
    try:
        reference_bytes = reference_file.getvalue()
        reference_hash = hashlib.sha256(reference_bytes).hexdigest()
        if reference_hash != baseline['dataset_sha256']:
            st.error('O CSV de referência não corresponde ao hash X_dev deste manifesto.')
            st.session_state.pop('t13_report', None)
        else:
            reference = pd.read_csv(io.BytesIO(reference_bytes))
            current = pd.read_csv(current_file)
            features = list(baseline['feature_names'])
            missing_reference = sorted(set(features) - set(reference.columns))
            missing_current = sorted(set(features) - set(current.columns))
            if missing_reference or missing_current:
                st.error(f'Contrato T05 incompleto. Referência ausente: {missing_reference}; atual ausente: {missing_current}.')
                st.session_state.pop('t13_report', None)
            else:
                numeric = [name for name in features if pd.api.types.is_numeric_dtype(reference[name])]
                categorical = [name for name in features if name not in numeric]
                raw = compare(
                    reference,
                    current,
                    numeric_features=numeric,
                    categorical_features=categorical,
                    psi_alert=float(baseline['psi_alert_threshold']),
                    model_version=baseline['model_version'],
                )
                report = enrich_comparison_list(
                    raw, baseline, current, missing_warning_pp=MISSING_WARNING_PP
                )
                report['prediction_drift'] = run_with_t05(
                    baseline,
                    current,
                    features,
                    predict_t05_real,
                    model_artifact_path=DEFAULT_MODEL_PATH,
                )
                st.session_state['t13_report'] = report
                DriftStore().save(report)
    except Exception as exc:
        st.error(f'Não foi possível comparar as amostras: {type(exc).__name__}: {exc}')

report = st.session_state.get('t13_report')
if report:
    st.subheader('Resultado agregado')
    features = report['features']
    attention = sum(item.get('psi_status') == 'atencao' for item in features)
    alerts = sum(item.get('psi_status') == 'alerta' for item in features)
    missing_alerts = sum(item.get('missingness', {}).get('warning', False) for item in features)
    x, y, z, w = st.columns(4)
    x.metric('Referência X_dev', report['reference_rows'])
    y.metric('Amostra atual', report['current_rows'])
    z.metric('PSI em atenção', attention)
    w.metric('PSI em alerta', alerts)
    st.metric('Features com mudança de missingness', missing_alerts)
    st.dataframe(pd.DataFrame(features), hide_index=True, width='stretch')
    prediction = report['prediction_drift']
    st.subheader('Prediction Drift | scores calibrados T05')
    score_left, score_middle, score_right = st.columns(3)
    score_left.metric('PSI dos scores', f"{prediction['psi']:.6f}")
    score_middle.metric('Classificação', prediction['status'].replace('_', ' ').title())
    score_right.metric('Referência / atual', f"{prediction['reference_count']} / {prediction['current_count']}")
    st.dataframe(
        pd.DataFrame({
            'Faixa inicial': prediction['bin_edges'][:-1],
            'Faixa final': prediction['bin_edges'][1:],
            'Referência': prediction['reference_counts'],
            'Atual': prediction['current_counts'],
        }),
        hide_index=True,
        width='stretch',
    )
    st.caption(f"Estado do manifesto: {report['baseline_status']} | KS é evidência complementar, não decisão de degradação.")

render_baseline_approval(BASELINE_PATH)

with st.expander('Histórico local de execuções agregadas'):
    try:
        rows = DriftStore().recent()
        st.dataframe(
            pd.DataFrame([{'run_id': r['run_id'], 'created_at_utc': r['created_at_utc'], 'alerts': r['alerts']} for r in rows]),
            hide_index=True,
            width='stretch',
        )
    except Exception as exc:
        st.error(f'Erro no histórico: {type(exc).__name__}')
