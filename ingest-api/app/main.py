import os
import redis
import time
from fastapi import FastAPI, HTTPException, Response, Request
from app.models import Reading
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest, Histogram

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_NAME = os.getenv("QUEUE_NAME", "readings")

READINGS_INGESTED = Counter(
    "readings_ingested",                          # name
    "Readings validated and pushed to the queue", # description (can see it in # HELP)
    ["type"],                                     # label: temperature / co2 / occupancy
)

HTTP_REQUESTS = Counter(
    "http_requests",              # -> http_requests_total 
    "HTTP requests handled",
    ["method", "path", "status"], # GET/POST, /readings, 202/422/503  
)

HTTP_DURATION = Histogram(
    "http_request_duration_seconds",     # histogram does not recieve _total
    "Time to handle an HTTP request",
    ["method", "path"],
)

app = FastAPI(title="ingest-api")

redis_client = redis.Redis.from_url(REDIS_URL, 
                                    socket_connect_timeout=2, # max 2 seconds to connect to Redis
                                    socket_timeout=2,         # max 2 seconds to respond to a command 
                                   ) 

# Liveness probe: Kubernetes restarts the container if this stops answering.
@app.get("/healthz") 
def healthz():
    return {"status": "ok"}

# Readiness probe: Kubernetes stops sending traffic to this pod while Redis is unreachable.
@app.get("/readyz")
def readyz():
    try:
        redis_client.ping()
    except (redis.ConnectionError, redis.TimeoutError):
        raise HTTPException(status_code=503, detail="redis unavailable")
    return {"status": "ready"}

@app.post("/readings", status_code=202)
def ingest_reading(reading: Reading):
    try:
        # Message format in the queue = Reading as JSON (see models.py).
        # analyzer consumes it with BRPOP from the other end (FIFO).
        # '{"room":"EC105","type":"co2","value":1120.0,"ts":"2026-12-04T13:00:00Z"}'
        redis_client.lpush(QUEUE_NAME, reading.model_dump_json())
    except (redis.ConnectionError, redis.TimeoutError):
        raise HTTPException(status_code=503, detail="queue unavailable")

    READINGS_INGESTED.labels(type=reading.type).inc()
    return {"status": "accepted"}

# Scraped by Prometheus (via ServiceMonitor)
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.middleware("http")

async def track_requests(request: Request, call_next):
    start = time.perf_counter()

    response = await call_next(request)

    duration = time.perf_counter() - start
    route = request.scope.get("route")
    path =  route.path if route else "unmatched"

    HTTP_REQUESTS.labels(method=request.method, path=path,
                         status=str(response.status_code)).inc()
    HTTP_DURATION.labels(method=request.method, path=path).observe(duration)

    return response