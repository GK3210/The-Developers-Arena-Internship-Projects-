import io, pytest
from deployment.app import create_app

NEW = {"Tenure": 4, "MonthlyCharges": 120, "Contract": "Month-to-month", "PaymentMethod": "Electronic Check", "PaperlessBilling": "Yes", "SeniorCitizen": 0}


@pytest.fixture(scope="module")
def client(): return create_app().test_client()


def test_health_and_model(client):
    assert client.get("/health").get_json()["status"] == "ok"; m = client.get("/api/model").get_json(); assert m["version"] and 0 < m["decision_threshold"] < 1


def test_index_page(client):
    r = client.get("/"); assert r.status_code == 200 and b"Churn Risk Scorer" in r.data


def test_schema(client):
    names = [f["name"] for f in client.get("/api/schema").get_json()["fields"]]; assert "Tenure" in names and "Contract" in names


def test_predict_ok(client):
    r = client.post("/api/predict", json={**NEW, "CustomerID": "X1"}); d = r.get_json(); assert r.status_code == 200 and d["customer_id"] == "X1" and d["risk_tier"] == "High" and d["top_risk_drivers"]


def test_predict_validation_error(client):
    r = client.post("/api/predict", json={**NEW, "Contract": "Weekly", "Tenure": -1}); d = r.get_json(); assert r.status_code == 422 and d["error"] == "validation_failed" and len(d["details"]) >= 2


def test_predict_bad_body(client):
    assert client.post("/api/predict", data="not json", content_type="text/plain").status_code == 422


def test_batch(client):
    r = client.post("/api/predict_batch", json={"customers": [NEW, {**NEW, "Tenure": 60, "Contract": "Two year"}]}); d = r.get_json(); assert r.status_code == 200 and d["count"] == 2 and d["contact_count"] == 1


def test_csv_upload(client):
    csv = "CustomerID,Tenure,MonthlyCharges,Contract,PaymentMethod,PaperlessBilling,SeniorCitizen\nA,4,120,Month-to-month,Electronic Check,Yes,0\nB,60,70,Two year,Bank Transfer,No,0\n"
    r = client.post("/api/score_csv", data={"file": (io.BytesIO(csv.encode()), "c.csv")}, content_type="multipart/form-data"); d = r.get_json(); assert r.status_code == 200 and [x["customer_id"] for x in d["results"]] == ["A", "B"]


def test_csv_missing_column(client):
    r = client.post("/api/score_csv", data="Tenure,MonthlyCharges\n1,2\n", content_type="text/csv"); assert r.status_code == 422 and "missing columns" in r.get_json()["details"][0]


def test_unknown_route(client):
    assert client.get("/nope").status_code == 404
