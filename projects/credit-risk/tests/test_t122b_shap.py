import pytest
from dashboard.components.shap_chart import shap_frame, make_shap_chart
from dashboard.components.report_metadata import _percent

SAMPLE = [
    {'feature': 'income_ratio', 'shap_value': -0.1287, 'direction': 'reduz_risco'},
    {'feature': 'loan_grade_A', 'shap_value': 0.0377, 'direction': 'aumenta_risco'},
]

def test_signed_values_and_order():
    frame = shap_frame(SAMPLE)
    assert frame.iloc[0]['feature'] == 'income_ratio'
    assert frame.iloc[0]['shap_value'] == -0.1287
    assert frame.iloc[1]['label'] == '+0.0377'
    assert make_shap_chart(SAMPLE) is not None


def test_invalid_direction_is_rejected():
    with pytest.raises(ValueError):
        shap_frame([{'feature': 'x', 'shap_value': .2, 'direction': 'reduz_risco'}])


def test_empty_and_metadata_missing():
    assert make_shap_chart([]) is None
    assert _percent(None) == 'Não informado'
    assert _percent(.1308615) == '13.09%'
