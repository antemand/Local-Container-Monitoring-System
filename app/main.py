from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import HTMLResponse
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("monitoring-app")

app = FastAPI(title="Local Monitoring App")

http_requests_total = Counter(
    "http_requests_total",
    "Ukupan broj HTTP zahtjeva",
    ["method", "endpoint", "status"],
)
http_errors_total = Counter(
    "http_errors_total",
    "Broj HTTP pogresaka",
)
http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "Vrijeme obrade HTTP zahtjeva u sekundama",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
ai_predictions_total = Counter(
    "ai_predictions_total",
    "Broj izvrsenih klasifikacija teksta",
    ["sentiment"],
)

POSITIVE_WORDS = {
    "great", "good", "excellent", "amazing", "love", "happy", "fantastic",
    "wonderful", "nice", "best", "awesome", "positive", "super", "perfect",
}
NEGATIVE_WORDS = {
    "bad", "terrible", "awful", "hate", "sad", "worst", "poor", "negative",
    "horrible", "ugly", "fail", "error", "problem", "broken", "slow",
}


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    start_time = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start_time

    endpoint = request.url.path
    method = request.method
    status = str(response.status_code)

    http_requests_total.labels(method=method, endpoint=endpoint, status=status).inc()
    http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)

    if response.status_code >= 400:
        http_errors_total.inc()
        logger.warning(
            "Neuobicajen dogadaj: %s %s vratio status %s", method, endpoint, status
        )

    logger.info(
        "HTTP zahtjev: %s %s -> %s (%.4f s)", method, endpoint, status, duration
    )

    return response


@app.get("/", response_class=HTMLResponse)
def index():
    logger.info("Pristup pocetnoj stranici")
    html = """
    <!DOCTYPE html>
    <html lang="hr">
    <head><meta charset="utf-8"><title>Local Monitoring App</title></head>
    <body>
        <h1>Local Monitoring App</h1>
        <p>Status aplikacije: aktivna</p>
        <p>Sustav za nadzor je aktivan.</p>
        <h2>Dostupni endpointi</h2>
        <ul>
            <li>GET /health</li>
            <li>GET /hello</li>
            <li>POST /predict</li>
            <li>GET /error</li>
            <li>GET /metrics</li>
        </ul>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


@app.get("/health")
def health():
    logger.info("Health check pozvan")
    return {"status": "healthy", "application": "Local Monitoring App"}


@app.get("/hello")
def hello():
    logger.info("Hello endpoint pozvan")
    return {"message": "Dobrodosli u Local Monitoring App!"}


@app.post("/predict")
async def predict(payload: dict):
    text = str(payload.get("text", ""))
    logger.info("Predict endpoint pozvan, tekst duljine %d", len(text))

    words = text.lower().split()
    pos = sum(1 for w in words if w.strip(".,!?") in POSITIVE_WORDS)
    neg = sum(1 for w in words if w.strip(".,!?") in NEGATIVE_WORDS)

    if pos > neg:
        sentiment = "positive"
    elif neg > pos:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    ai_predictions_total.labels(sentiment=sentiment).inc()

    return {
        "text": text,
        "sentiment": sentiment,
        "characters": len(text),
        "method": "Local rule-based sentiment classification",
    }


@app.get("/error")
def error_endpoint():
    logger.error("Namjerno generirana pogreska na /error endpointu")
    raise HTTPException(status_code=500, detail="Namjerna demonstracijska pogreska")


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
