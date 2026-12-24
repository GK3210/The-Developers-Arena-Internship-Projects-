import numpy as np, pandas as pd, pytest
from src.config import analytic_threshold
from src.data import validate_frame, load_raw, quality_report, INPUT_COLUMNS
from src.economics import campaign_outcome, expected_net_benefit
from src.features import ChurnFeatures, FEATURE_COLUMNS
from src.monitoring import psi_numeric, psi_categorical, drift_report
from src.predict import ChurnScorer, ValidationError

NEW = {"Tenure": 4, "MonthlyCharges": 120, "Contract": "Month-to-month", "PaymentMethod": "Electronic Check", "PaperlessBilling": "Yes", "SeniorCitizen": 0}
OLD = {"Tenure": 48, "MonthlyCharges": 70, "Contract": "Two year", "PaymentMethod": "Bank Transfer", "PaperlessBilling": "No", "SeniorCitizen": 0}


@pytest.fixture(scope="module")
def scorer(): return ChurnScorer.load()


def test_raw_data_is_valid():
    df = load_raw(); assert validate_frame(df, require_target=True) == []; q = quality_report(df); assert q["rows"] == 500 and q["missing_cells"] == 0


def test_validation_catches_problems():
    bad = pd.DataFrame([{**NEW, "Tenure": -3, "Contract": "Weekly"}]); issues = validate_frame(bad); assert any("Tenure" in i for i in issues) and any("Contract" in i for i in issues)
    assert "missing columns" in validate_frame(pd.DataFrame([{"Tenure": 1}]))[0]


def test_feature_matrix_shape_and_unseen_category():
    X = pd.DataFrame([NEW, {**OLD, "PaymentMethod": "Crypto"}]); F = ChurnFeatures().transform(X); assert list(F.columns) == FEATURE_COLUMNS and F.shape == (2, len(FEATURE_COLUMNS)) and not F.isna().any().any()
    assert F.loc[1, [c for c in F.columns if c.startswith("PaymentMethod_")]].sum() == 0
    assert F.loc[0, "NewMonthToMonth"] == 1 and F.loc[1, "NewMonthToMonth"] == 0


def test_break_even_threshold():
    assert analytic_threshold() == pytest.approx(1 / (0.3 * 12)); assert expected_net_benefit(analytic_threshold(), 100) == pytest.approx(0, abs=1e-9)


def test_campaign_outcome_arithmetic():
    r = campaign_outcome([1, 0, 1], [0.9, 0.8, 0.1], [100, 50, 200], 0.5, save_rate=0.5, incentive_months=1, horizon=12)
    assert r["contacted"] == 2 and r["churners_reached"] == 1 and r["cost"] == 150 and r["revenue_saved"] == 0.5 * 12 * 100


def test_psi_detects_shift():
    rng = np.random.default_rng(0); a = rng.normal(0, 1, 2000); assert psi_numeric(a, rng.normal(0, 1, 2000)) < 0.1 and psi_numeric(a, rng.normal(2, 1, 2000)) > 0.25
    assert psi_categorical(["a"] * 90 + ["b"] * 10, ["a"] * 10 + ["b"] * 90) > 0.25


def test_scores_are_probabilities_and_ordered(scorer):
    a, b = scorer.score([NEW, OLD], explain=False); assert 0 <= a["churn_probability"] <= 1 and 0 <= b["churn_probability"] <= 1; assert a["churn_probability"] > b["churn_probability"]
    assert a["contact"] and not b["contact"] and a["risk_tier"] == "High" and b["risk_tier"] == "Low"


def test_drivers_and_actions_present(scorer):
    r = scorer.score([NEW])[0]; assert len(r["top_risk_drivers"]) == 3 and r["recommended_actions"] and r["top_risk_drivers"][0]["feature"] == "Tenure"


def test_invalid_input_raises(scorer):
    with pytest.raises(ValidationError): scorer.score([{**NEW, "Tenure": "abc"}])
    with pytest.raises(ValidationError): scorer.score([])
