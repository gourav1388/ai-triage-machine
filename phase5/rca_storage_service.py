"""
RCA Storage Service - FastAPI Backend
======================================

RESTful API for storing and retrieving anomaly RCAs from PostgreSQL.
Provides endpoints for:
- Storing RCAs from anomaly detection service
- Querying RCAs by time range, service, severity
- Generating Grafana annotations
- Natural language query interface

Author: Research Student (BITS Pilani)
Date: July 5, 2026
Phase: 5 - Real-Time Integration Enhancement
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from uuid import UUID

import psycopg2
from psycopg2.extras import RealDictCursor, Json
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import requests
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from project root
project_root = Path(__file__).parent.parent
env_path = project_root / '.env'
load_dotenv(dotenv_path=env_path)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Anomaly RCA Storage API",
    description="Backend API for storing and querying AI-generated root cause analyses",
    version="1.0.0"
)

# CORS for Grafana integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to Grafana domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database connection
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://grafana:grafana_rca_2025@localhost:5432/anomaly_rca")

# Perplexity API configuration
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
PERPLEXITY_MODEL = os.getenv("PERPLEXITY_MODEL", "sonar")
PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").lower()


def get_db_connection():
    """Get PostgreSQL database connection"""
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


def generate_chat_completion(system_prompt: str, user_prompt: str) -> str:
    """Use Perplexity first (or Gemini when selected), with a Gemini fallback."""
    providers = ['gemini', 'perplexity'] if LLM_PROVIDER == 'gemini' else ['perplexity', 'gemini']
    errors = []

    for provider in providers:
        try:
            if provider == 'perplexity' and PERPLEXITY_API_KEY:
                response = requests.post(
                    PERPLEXITY_API_URL,
                    headers={"Authorization": f"Bearer {PERPLEXITY_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": PERPLEXITY_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "max_tokens": 800,
                        "temperature": 0.2
                    },
                    timeout=30
                )
                response.raise_for_status()
                return response.json()['choices'][0]['message']['content']

            if provider == 'gemini' and GEMINI_API_KEY:
                response = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
                    headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
                    json={
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"parts": [{"text": user_prompt}]}],
                        "generationConfig": {"maxOutputTokens": 800, "temperature": 0.2}
                    },
                    timeout=30
                )
                response.raise_for_status()
                return response.json()['candidates'][0]['content']['parts'][0]['text']
        except requests.RequestException as exc:
            errors.append(f"{provider}: {exc}")
            logger.warning("%s provider unavailable; trying fallback", provider.capitalize())
        except (KeyError, IndexError, TypeError) as exc:
            errors.append(f"{provider}: invalid response ({exc})")

    raise HTTPException(
        status_code=502,
        detail="No configured LLM provider could complete the request. " + "; ".join(errors)
    )


# Pydantic models
class AnomalyCreate(BaseModel):
    """Model for creating a new anomaly record"""
    anomaly_id: str = Field(..., description="Unique anomaly identifier (e.g., realtime_20261205_142320)")
    service_name: Optional[str] = Field(None, description="Service that caused the anomaly")
    severity: str = Field(..., description="Severity level: high, critical, low")
    detection_type: str = Field(..., description="Detection method: threshold, ml, dual")
    cpu_utilization: Optional[float] = None
    memory_utilization: Optional[float] = None
    system_load_1m: Optional[float] = None
    system_load_5m: Optional[float] = None
    system_load_15m: Optional[float] = None
    ml_anomaly_score: Optional[float] = None
    ml_model_used: Optional[str] = None
    features_json: Optional[Dict[str, Any]] = None


class RCACreate(BaseModel):
    """Model for creating RCA analysis"""
    anomaly_id: str = Field(..., description="Anomaly ID to link RCA to")
    rca_text: str = Field(..., description="Full RCA markdown text")
    rca_summary: Optional[str] = Field(None, max_length=200, description="Short summary")
    generated_by: str = Field(..., description="Generator: perplexity, openai, manual")
    model_used: Optional[str] = None
    generation_time_seconds: Optional[float] = None
    tokens_used: Optional[int] = None
    similar_cases_count: Optional[int] = 0
    similar_cases_json: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None


class AnomalyWithRCA(BaseModel):
    """Combined anomaly + RCA response model"""
    id: str
    anomaly_id: str
    detected_at: datetime
    service_name: Optional[str]
    severity: str
    detection_type: str
    cpu_utilization: Optional[float]
    memory_utilization: Optional[float]
    ml_anomaly_score: Optional[float]
    rca_summary: Optional[str]
    rca_text: Optional[str]
    generated_by: Optional[str]
    model_used: Optional[str]
    generation_time_seconds: Optional[float]
    similar_cases_count: Optional[int]


class NLQueryRequest(BaseModel):
    """Natural language query request"""
    question: str = Field(..., description="User's natural language question")
    context_hours: int = Field(24, description="Hours of context to consider", ge=1, le=168)


class NLQueryResponse(BaseModel):
    """Natural language query response"""
    answer: str
    relevant_anomalies: List[Dict[str, Any]]
    query_time_seconds: float


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        conn = get_db_connection()
        conn.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Database connection failed: {str(e)}")


@app.post("/api/anomalies")
async def create_anomaly(anomaly: AnomalyCreate):
    """
    Create a new anomaly record

    This is called by the anomaly detection service when an anomaly is detected.
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO anomalies (
                anomaly_id, service_name, severity, detection_type,
                cpu_utilization, memory_utilization,
                system_load_1m, system_load_5m, system_load_15m,
                ml_anomaly_score, ml_model_used, features_json
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, anomaly_id, detected_at
        """, (
            anomaly.anomaly_id,
            anomaly.service_name,
            anomaly.severity,
            anomaly.detection_type,
            anomaly.cpu_utilization,
            anomaly.memory_utilization,
            anomaly.system_load_1m,
            anomaly.system_load_5m,
            anomaly.system_load_15m,
            anomaly.ml_anomaly_score,
            anomaly.ml_model_used,
            Json(anomaly.features_json) if anomaly.features_json else None
        ))

        result = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()

        logger.info(f"✓ Created anomaly: {anomaly.anomaly_id}")
        return {"status": "created", "id": str(result['id']), "anomaly_id": result['anomaly_id']}

    except psycopg2.IntegrityError as e:
        logger.warning(f"Anomaly already exists: {anomaly.anomaly_id}")
        raise HTTPException(status_code=409, detail=f"Anomaly {anomaly.anomaly_id} already exists")
    except Exception as e:
        logger.error(f"Error creating anomaly: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/rca")
async def create_rca(rca: RCACreate):
    """
    Create RCA analysis for an anomaly

    Also creates a Grafana annotation for timeline hover tooltips.
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Get anomaly UUID by anomaly_id
        cur.execute("SELECT id, detected_at FROM anomalies WHERE anomaly_id = %s", (rca.anomaly_id,))
        anomaly = cur.fetchone()

        if not anomaly:
            raise HTTPException(status_code=404, detail=f"Anomaly {rca.anomaly_id} not found")

        # Insert RCA
        cur.execute("""
            INSERT INTO rca_analyses (
                anomaly_id, rca_text, rca_summary, generated_by, model_used,
                generation_time_seconds, tokens_used, similar_cases_count,
                similar_cases_json, confidence_score
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            anomaly['id'],
            rca.rca_text,
            rca.rca_summary,
            rca.generated_by,
            rca.model_used,
            rca.generation_time_seconds,
            rca.tokens_used,
            rca.similar_cases_count,
            Json(rca.similar_cases_json) if rca.similar_cases_json else None,
            rca.confidence_score
        ))

        rca_id = cur.fetchone()['id']

        # Create Grafana annotation
        detected_at_ms = int(anomaly['detected_at'].timestamp() * 1000)
        annotation_text = rca.rca_summary if rca.rca_summary else rca.rca_text[:200] + "..."

        cur.execute("""
            INSERT INTO grafana_annotations (anomaly_id, time, text, title, tags)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            anomaly['id'],
            detected_at_ms,
            annotation_text,
            f"Anomaly: {rca.anomaly_id}",
            [rca.generated_by, "anomaly"]
        ))

        conn.commit()
        cur.close()
        conn.close()

        logger.info(f"✓ Created RCA for {rca.anomaly_id} (generated by {rca.generated_by})")
        return {"status": "created", "rca_id": str(rca_id), "annotation": "created"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating RCA: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/anomalies", response_model=List[AnomalyWithRCA])
async def get_anomalies(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: Optional[str] = None,
    severity: Optional[str] = None,
    hours: int = Query(24, description="Look back hours")
):
    """
    Get anomalies with RCA analysis

    Query parameters:
    - limit: Number of results (1-100)
    - offset: Pagination offset
    - service: Filter by service name
    - severity: Filter by severity (high, critical, low)
    - hours: Look back time window in hours (default: 24)
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Build query with filters
        query = """
            SELECT * FROM anomalies_with_rca
            WHERE detected_at >= NOW() - INTERVAL '%s hours'
        """
        params = [hours]

        if service:
            query += " AND service_name = %s"
            params.append(service)

        if severity:
            query += " AND severity = %s"
            params.append(severity)

        query += " ORDER BY detected_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        cur.execute(query, tuple(params))
        results = cur.fetchall()

        cur.close()
        conn.close()

        return [dict(row) for row in results]

    except Exception as e:
        logger.error(f"Error fetching anomalies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/annotations")
async def get_grafana_annotations(
    from_: int = Query(..., alias="from", description="Start time (Unix ms)"),
    to: int = Query(..., description="End time (Unix ms)"),
    tags: Optional[str] = Query(None, description="Comma-separated tags")
):
    """
    Grafana-compatible annotations endpoint

    Returns annotations for timeline hover tooltips.
    Format: https://grafana.com/docs/grafana/latest/developers/plugins/add-annotations/
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        query = """
            SELECT time, text, title, tags
            FROM grafana_annotations
            WHERE time >= %s AND time <= %s
            ORDER BY time DESC
        """

        cur.execute(query, (from_, to))
        results = cur.fetchall()

        cur.close()
        conn.close()

        # Format for Grafana
        annotations = []
        for row in results:
            annotations.append({
                "time": row['time'],
                "text": row['text'],
                "title": row['title'],
                "tags": row['tags']
            })

        return annotations

    except Exception as e:
        logger.error(f"Error fetching annotations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stats")
async def get_statistics():
    """Get anomaly detection statistics"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Total anomalies
        cur.execute("SELECT COUNT(*) as total FROM anomalies")
        total_anomalies = cur.fetchone()['total']

        # Anomalies by severity
        cur.execute("""
            SELECT severity, COUNT(*) as count
            FROM anomalies
            GROUP BY severity
        """)
        by_severity = {row['severity']: row['count'] for row in cur.fetchall()}

        # Anomalies by service
        cur.execute("""
            SELECT service_name, COUNT(*) as count
            FROM anomalies
            WHERE service_name IS NOT NULL
            GROUP BY service_name
            ORDER BY count DESC
            LIMIT 10
        """)
        by_service = {row['service_name']: row['count'] for row in cur.fetchall()}

        # Recent anomalies (last 24h)
        cur.execute("""
            SELECT COUNT(*) as count
            FROM anomalies
            WHERE detected_at >= NOW() - INTERVAL '24 hours'
        """)
        last_24h = cur.fetchone()['count']

        cur.close()
        conn.close()

        return {
            "total_anomalies": total_anomalies,
            "by_severity": by_severity,
            "by_service": by_service,
            "last_24_hours": last_24h
        }

    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/query", response_model=NLQueryResponse)
async def natural_language_query(request: NLQueryRequest):
    """
    Natural Language Query Interface

    Allows users to ask questions like:
    - "What was the anomaly at 3:05 PM?"
    - "Show me critical anomalies in the last hour"
    - "Why did CPU spike yesterday?"

    Uses the configured LLM provider to generate intelligent responses based on anomaly context.
    """
    import time
    start_time = time.time()

    try:
        # Fetch recent anomalies for context
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT
                anomaly_id, detected_at, service_name, severity,
                cpu_utilization, memory_utilization, system_load_1m,
                rca_summary, rca_text
            FROM anomalies_with_rca
            WHERE detected_at >= NOW() - INTERVAL '%s hours'
            ORDER BY detected_at DESC
            LIMIT 20
        """, (request.context_hours,))

        anomalies = cur.fetchall()
        cur.close()
        conn.close()

        # Build context for the selected LLM provider.
        context_text = f"You are an AI assistant helping analyze system anomalies. Here are the recent anomalies from the last {request.context_hours} hours:\n\n"

        relevant_anomalies = []
        for i, anomaly in enumerate(anomalies, 1):
            context_text += f"{i}. **{anomaly['anomaly_id']}** (Detected: {anomaly['detected_at']})\n"
            context_text += f"   - Severity: {anomaly['severity']}\n"
            context_text += f"   - CPU: {anomaly['cpu_utilization']:.1f}%, Memory: {anomaly['memory_utilization']:.1f}%\n"
            if anomaly['rca_summary']:
                context_text += f"   - RCA Summary: {anomaly['rca_summary']}\n"
            context_text += "\n"

            relevant_anomalies.append({
                "anomaly_id": anomaly['anomaly_id'],
                "detected_at": anomaly['detected_at'].isoformat(),
                "severity": anomaly['severity'],
                "cpu": anomaly['cpu_utilization'],
                "memory": anomaly['memory_utilization'],
                "rca_summary": anomaly['rca_summary']
            })

        answer = generate_chat_completion(context_text, request.question)

        query_time = time.time() - start_time

        logger.info(f"✓ NL Query processed in {query_time:.2f}s: {request.question[:50]}...")

        return NLQueryResponse(
            answer=answer,
            relevant_anomalies=relevant_anomalies[:5],  # Return top 5 most relevant
            query_time_seconds=round(query_time, 2)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing NL query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/rca/view")
async def view_rca():
    """
    Serve RCA viewer HTML page

    Access via: http://localhost:8002/rca/view?anomaly_id=realtime_20261206_152437
    """
    html_path = os.path.join(os.path.dirname(__file__), "rca_viewer.html")

    if not os.path.exists(html_path):
        raise HTTPException(status_code=404, detail="RCA viewer HTML not found")

    return FileResponse(html_path, media_type="text/html")


@app.get("/chat")
async def chat_interface():
    """
    Serve Natural Language Query Chat Interface

    Access via: http://localhost:8002/chat
    """
    html_path = os.path.join(os.path.dirname(__file__), "rca_chat.html")

    if not os.path.exists(html_path):
        raise HTTPException(status_code=404, detail="Chat interface HTML not found")

    return FileResponse(html_path, media_type="text/html")


if __name__ == "__main__":
    import uvicorn
    import sys

    print("\n" + "=" * 70)
    print("RCA Storage Service - FastAPI Backend")
    print("=" * 70)
    print(f"Database: {DATABASE_URL}")
    print("Starting server on http://0.0.0.0:8002")
    print("API Docs: http://localhost:8002/docs")
    print("=" * 70 + "\n")
    sys.stdout.flush()

    # Run with explicit log_level to ensure we see requests
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="info", access_log=True)
