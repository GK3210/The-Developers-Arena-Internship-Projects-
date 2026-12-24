#!/usr/bin/env bash
# Starts the service, exercises every endpoint with curl and prints the responses. Usage: bash deployment/demo.sh [flask|gunicorn]
set -u; cd "$(dirname "$0")/.."; MODE=${1:-flask}; PORT=${PORT:-5055}; export PORT
if [ "$MODE" = gunicorn ]; then gunicorn --bind 127.0.0.1:$PORT "deployment.app:create_app()" >/tmp/srv.log 2>&1 & else python3 deployment/app.py >/tmp/srv.log 2>&1 & fi
PID=$!; trap "kill $PID 2>/dev/null" EXIT
for i in $(seq 1 40); do curl -s localhost:$PORT/health >/dev/null && break; sleep 0.5; done
B=http://127.0.0.1:$PORT; J='Content-Type: application/json'
echo "### GET /health";            curl -s $B/health
echo; echo "### POST /api/predict (new month-to-month customer)"
curl -s -X POST $B/api/predict -H "$J" -d '{"CustomerID":"DEMO-1","Tenure":4,"MonthlyCharges":120,"Contract":"Month-to-month","PaymentMethod":"Electronic Check","PaperlessBilling":"Yes","SeniorCitizen":0}' | python3 -m json.tool
echo "### POST /api/predict (established two-year customer)"
curl -s -X POST $B/api/predict -H "$J" -d '{"CustomerID":"DEMO-2","Tenure":48,"MonthlyCharges":70,"Contract":"Two year","PaymentMethod":"Bank Transfer","PaperlessBilling":"No","SeniorCitizen":0}' | python3 -c "import sys,json; d=json.load(sys.stdin); print(json.dumps({k:d[k] for k in ['customer_id','churn_probability','risk_tier','contact','recommended_actions']},indent=2))"
echo "### POST /api/predict with invalid input (expects HTTP 422)"
curl -s -w '\nHTTP %{http_code}\n' -X POST $B/api/predict -H "$J" -d '{"Tenure":-5,"MonthlyCharges":120,"Contract":"Weekly","PaymentMethod":"Cash","PaperlessBilling":"Yes","SeniorCitizen":0}'
echo "### POST /api/score_csv (data/raw/customer_churn.csv, first 5 rows shown)"
python3 - <<PY
import pandas as pd, subprocess, json, io
df = pd.read_csv("data/raw/customer_churn.csv").drop(columns=["TotalCharges", "Churn"]); out = subprocess.run(["curl","-s","-X","POST","$B/api/score_csv","-H","Content-Type: text/csv","--data-binary","@-"], input=df.to_csv(index=False), capture_output=True, text=True).stdout
d = json.loads(out); print("scored", d["count"], "customers; flagged for contact:", d["contact_count"]); print(pd.DataFrame(d["results"])[["customer_id","churn_probability","risk_tier","contact"]].sort_values("churn_probability", ascending=False).head(5).to_string(index=False))
PY
echo "### latency (single prediction, 20 calls)"
python3 - <<PY
import time, json, urllib.request
body = json.dumps({"Tenure":4,"MonthlyCharges":120,"Contract":"Month-to-month","PaymentMethod":"Electronic Check","PaperlessBilling":"Yes","SeniorCitizen":0}).encode(); t=[]
for _ in range(20):
    s=time.time(); urllib.request.urlopen(urllib.request.Request("$B/api/predict", body, {"Content-Type":"application/json"})).read(); t.append((time.time()-s)*1000)
t.sort(); print(f"median {t[10]:.0f} ms, p95 {t[18]:.0f} ms")
PY
echo "### GET / (frontend)"; curl -s -o /dev/null -w 'HTTP %{http_code}, %{size_download} bytes\n' $B/
