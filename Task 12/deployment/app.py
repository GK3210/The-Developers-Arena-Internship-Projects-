"""Churn-risk web service: JSON API plus a single-page frontend.

Run locally:        python deployment/app.py          (http://127.0.0.1:5000)
Production server:  gunicorn --bind 0.0.0.0:5000 "deployment.app:create_app()"
"""
import io, logging, os, sys
from pathlib import Path
import pandas as pd
from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from src.data import CATEGORIES, INPUT_COLUMNS, RANGES                         # noqa: E402
from src.predict import ChurnScorer, ValidationError                          # noqa: E402

MAX_BATCH = 1000
EXAMPLES = {"new_month_to_month": {"Tenure": 4, "MonthlyCharges": 120, "Contract": "Month-to-month", "PaymentMethod": "Electronic Check", "PaperlessBilling": "Yes", "SeniorCitizen": 0},
            "established_two_year": {"Tenure": 48, "MonthlyCharges": 70, "Contract": "Two year", "PaymentMethod": "Bank Transfer", "PaperlessBilling": "No", "SeniorCitizen": 0}}


def schema():
    fields = [{"name": "Tenure", "type": "integer", "required": True, "min": RANGES["Tenure"][0], "max": RANGES["Tenure"][1], "description": "Months as a customer"},
              {"name": "MonthlyCharges", "type": "number", "required": True, "min": RANGES["MonthlyCharges"][0], "max": RANGES["MonthlyCharges"][1], "description": "Current monthly bill"},
              {"name": "SeniorCitizen", "type": "integer", "required": True, "allowed": [0, 1], "description": "1 if senior citizen"}]
    fields += [{"name": k, "type": "string", "required": True, "allowed": v, "description": k} for k, v in CATEGORIES.items()]
    fields.append({"name": "CustomerID", "type": "string", "required": False, "description": "Optional identifier echoed back in the response"})
    return fields


def create_app(scorer=None):
    app = Flask(__name__, template_folder=str(Path(__file__).parent / "templates")); app.config["JSON_SORT_KEYS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"); log = logging.getLogger("churn-api")
    scorer = scorer or ChurnScorer.load()

    @app.get("/")
    def index():
        return render_template("index.html", info=scorer.info(), examples=EXAMPLES, categories=CATEGORIES)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "model_version": scorer.metadata["version"]})

    @app.get("/api/model")
    def model_info():
        return jsonify(scorer.info())

    @app.get("/api/schema")
    def get_schema():
        return jsonify({"fields": schema(), "examples": EXAMPLES})

    @app.post("/api/predict")
    def predict():
        body = request.get_json(silent=True)
        if not isinstance(body, dict): raise ValidationError(["request body must be a JSON object with the customer fields"])
        res = scorer.score([body], explain=True)[0]; log.info("predict tier=%s", res["risk_tier"]); return jsonify(res)

    @app.post("/api/predict_batch")
    def predict_batch():
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("customers"), list): raise ValidationError(['request body must be {"customers": [ ... ]}'])
        if len(body["customers"]) > MAX_BATCH: raise ValidationError([f"at most {MAX_BATCH} customers per request"])
        explain = request.args.get("explain", "false").lower() == "true"; res = scorer.score(body["customers"], explain=explain); log.info("batch n=%d", len(res))
        return jsonify({"count": len(res), "contact_count": sum(r["contact"] for r in res), "results": res})

    @app.post("/api/score_csv")
    def score_csv():
        raw = request.files["file"].read().decode("utf-8-sig") if "file" in request.files else request.get_data(as_text=True)
        if not raw.strip(): raise ValidationError(["empty file: upload a CSV with a header row"])
        try: df = pd.read_csv(io.StringIO(raw))
        except Exception as e: raise ValidationError([f"could not read CSV: {e}"])
        if len(df) > MAX_BATCH: raise ValidationError([f"at most {MAX_BATCH} rows per upload"])
        res = scorer.score(df.to_dict("records"), explain=False); log.info("csv rows=%d", len(res)); return jsonify({"count": len(res), "contact_count": sum(r["contact"] for r in res), "results": res})

    @app.errorhandler(ValidationError)
    def on_validation(e): return jsonify({"error": "validation_failed", "details": e.errors}), 422

    @app.errorhandler(404)
    def on_404(e): return jsonify({"error": "not_found"}), 404

    @app.errorhandler(413)
    def on_413(e): return jsonify({"error": "payload_too_large", "details": ["maximum upload size is 2 MB"]}), 413

    @app.errorhandler(Exception)
    def on_error(e):
        if hasattr(e, "code") and isinstance(e.code, int) and e.code < 500: return jsonify({"error": e.name.lower().replace(" ", "_")}), e.code
        log.exception("unhandled error"); return jsonify({"error": "internal_error"}), 500
    return app


if __name__ == "__main__":
    create_app().run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)))
