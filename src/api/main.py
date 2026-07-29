from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import os
from typing import Optional
import uvicorn
import logging

app = FastAPI(title="AI Observability API")
logging.basicConfig(level=logging.INFO)

PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://localhost:9090")
LOKI_URL = os.environ.get("LOKI_URL", "http://localhost:3100")

class AnalyzeRequest(BaseModel):
    query: str
    kpi: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    context: Optional[dict] = None

@app.get("/health")
def health():
    return {"status": "ok"}

def prom_query_range(expr, start, end, step="30s"):
    url = f"{PROMETHEUS_URL}/api/v1/query_range"
    params = {"query": expr, "start": start, "end": end, "step": step}
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def loki_query(query, start, end):
    url = f"{LOKI_URL}/loki/api/v1/query_range"
    payload = {"query": query, "start": start, "end": end}
    r = requests.post(url, json=payload, timeout=30)
    r.raise_for_status()
    return r.json()

@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    try:
        metrics = {}
        logs = {}
        # Fetch metrics if KPI and time provided
        if req.kpi and req.start and req.end:
            logging.info(f"Querying Prometheus for {req.kpi} from {req.start} to {req.end}")
            metrics = prom_query_range(req.kpi, req.start, req.end)
        # Fetch logs if service context provided
        if req.context and "service" in req.context:
            svc = req.context.get("service")
            q = f'{{app="{svc}"}} |= "ERROR"'
            logging.info(f"Querying Loki for service {svc}")
            logs = loki_query(q, req.start, req.end)
        # Placeholder summary until ML & RAG integrated
        summary = "Placeholder summary: ML models and RAG pipeline not yet integrated."
        return {"summary": summary, "metrics": metrics, "logs_snippet": logs}
    except Exception as e:
        logging.exception("Error in /analyze")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
