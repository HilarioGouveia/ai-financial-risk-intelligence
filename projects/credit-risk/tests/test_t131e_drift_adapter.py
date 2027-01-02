import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.credit_drift_baseline_adapter import enrich_comparison, enrich_comparison_list
from src.credit_drift import compare

def baseline():
    return {"status":"pending_validation","psi_warning_threshold":.1,"psi_alert_threshold":.25,"statistics":{"features":{"grade":{"missing":1,"count":9}}}}

def test_thresholds_and_missing():
    current=pd.DataFrame({"grade":[None,None,"Z","Z","A","A","A","A","A","A"]})
    for psi,status in ((.09,"estavel"),(.1,"atencao"),(.25,"alerta")):
        result=enrich_comparison({"features":{"grade":{"psi":psi,"unknown_categories":["Z"]}}},baseline(),current)
        assert result["features"]["grade"]["psi_status"]==status
        assert result["features"]["grade"]["unknown_categories"]==["Z"]
        assert result["features"]["grade"]["missingness"]["delta_percentage_points"]==pytest.approx(10)

def test_original_untouched():
    source={"features":{"grade":{"psi":.2}}}
    enrich_comparison(source,baseline(),pd.DataFrame({"grade":["A"]}))
    assert source=={"features":{"grade":{"psi":.2}}}

def test_reject_missing_feature():
    with pytest.raises(ValueError): enrich_comparison({"features":{"x":{"psi":.1}}},baseline(),pd.DataFrame({"grade":["A"]}))

def test_integrates_real_list_result_without_changing_shape():
    reference=pd.DataFrame({"grade":["A","B"]*50})
    current=reference.copy()
    current.loc[:19,"grade"]="UNSEEN"
    current.loc[20:49,"grade"]=None
    raw=compare(reference,current,numeric_features=[],categorical_features=["grade"])
    result=enrich_comparison_list(raw,baseline(),current)
    feature=result["features"][0]
    assert isinstance(result["features"],list)
    assert feature["feature"]=="grade"
    assert feature["psi_status"]=="alerta"
    assert feature["missingness"]["current_missing_count"]==30
    assert feature["missingness"]["warning"]

def test_insufficient_data_has_explicit_status():
    current=pd.DataFrame({"score":[1,2,3]})
    raw=compare(current,current,numeric_features=["score"])
    ref={"status":"pending_validation","psi_warning_threshold":.10,"psi_alert_threshold":.25,
         "statistics":{"features":{"score":{"missing":0,"count":3}}}}
    result=enrich_comparison_list(raw,ref,current)
    assert result["features"][0]["psi_status"]=="dados_insuficientes"
