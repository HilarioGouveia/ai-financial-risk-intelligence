from pathlib import Path
import joblib
import numpy as np
import pytest
from src.config import NUMERIC_COLS, CATEGORICAL_COLS


def test_t05_artifact_if_present(credit_df):
    path = Path('artifacts/t05/t05_calibrated_pipeline.joblib')
    if not path.exists():
        pytest.skip('Artefato T05 ainda não existe neste ambiente')
    # Apenas artefatos locais criados pelo usuário. Nunca carregar joblib desconhecido.
    model = joblib.load(path)
    p = model.predict_proba(credit_df.iloc[:5][NUMERIC_COLS + CATEGORICAL_COLS])[:, 1]
    assert len(p) == 5
    assert np.isfinite(p).all()
    assert ((p >= 0) & (p <= 1)).all()
