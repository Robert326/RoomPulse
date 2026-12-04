import os
import redis
from fastapi import FastAPI, HTTPException
from app.models import Reading

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_NAME = os.getenv("QUEUE_NAME", "readings")

app = FastAPI(title="ingest-api")

redis_client = redis.Redis.from_url(REDIS_URL)

@app.get("/healthz")

# Liveness probe: Kubernetes restarts the container if this stops answering. 
def healthz():
    return {"status": "ok"}

@app.post("/readings", status_code=202)

def ingest_reading(reading: Reading):
    try:
        # Message format in the queue = Reading as JSON (see models.py).
        # analyzer consumes it with BRPOP from the other end (FIFO).
        # '{"room":"EC105","type":"co2","value":1120.0,"ts":"2026-12-04T13:00:00Z"}'
        redis_client.lpush(QUEUE_NAME, reading.model_dump_json())
    except redis.ConnectionError:
        raise HTTPException(status_code=503, detail="queue unavailable")
    return {"status": "accepted"}
