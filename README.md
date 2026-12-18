# Local Container Monitoring System

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![License: MIT](https://img.shields.io/badge/License-MIT-green)

A FastAPI application with built-in Prometheus metrics and Grafana dashboards, packaged in Docker containers and wired together with Docker Compose. Everything runs on your machine: no cloud account, no external services.

![Local Monitoring App home page](screenshots/01-home.png)

## What this is

This project monitors a containerized web application end to end. The app exposes metrics in Prometheus format, Prometheus scrapes them every 5 seconds, and Grafana renders them on a dashboard that is provisioned automatically on first start. Application logs go to stdout, so `docker compose logs` gives you the full picture without any extra tooling.

It is a local demo and learning project, not a production deployment. The limitations section at the bottom says exactly what that means.

## Screenshots

| | |
|---|---|
| ![Health endpoint](screenshots/02-health.png) | ![Prometheus targets](screenshots/03-prometheus-targets.png) |
| `/health` response | Prometheus scrape target, status UP |
| ![Prometheus metrics](screenshots/04-prometheus-metrics.png) | ![Grafana dashboard](screenshots/05-grafana-dashboard.png) |
| Raw metrics on `/metrics` | Grafana overview dashboard |

## Architecture

Three containers on a shared bridge network (`monitoring-net`):

```
                +---------------------------+
                |       FastAPI app         |  :8000
                |   exposes /metrics        |
                +-------------+-------------+
                              | scrape every 5s
                +-------------v-------------+
                |         Prometheus        |  :9090
                +-------------+-------------+
                              | query
                +-------------v-------------+
                |          Grafana          |  :3000
                +---------------------------+
```

Logs are handled separately from metrics. The app writes plain-text log lines to stdout, and Docker makes them available through `docker compose logs`. Metrics tell you *what* changed; logs tell you *why*.

## Tech stack

- **Python 3.12 / FastAPI** running under Uvicorn
- **prometheus-client** for instrumentation
- **Prometheus** v2.55.0 for scraping and storage
- **Grafana** 11.2.0 for visualization (provisioned, nothing to click through)
- **Docker** and **Docker Compose** for packaging and orchestration

## Quick start

Prerequisites: Docker Desktop with Docker Compose. Python 3.12+ only if you want to run the tests locally.

```bash
git clone https://github.com/antemand/Local-Container-Monitoring-System.git
cd Local-Container-Monitoring-System
docker compose up -d --build
```

Once the containers are up:

| Service    | URL                            |
|------------|--------------------------------|
| App        | http://localhost:8000          |
| Swagger UI | http://localhost:8000/docs     |
| Prometheus | http://localhost:9090          |
| Grafana    | http://localhost:3000          |

Grafana login is `admin` / `admin`. Change those credentials if the instance is reachable by anyone else.

Useful commands:

```bash
docker compose logs -f app      # follow app logs
docker compose down             # stop everything
docker compose down -v          # also delete the Prometheus/Grafana data volumes
```

## Endpoints

| Method | Path       | Description                                             |
|--------|------------|---------------------------------------------------------|
| GET    | `/`        | Home page with a short service overview                 |
| GET    | `/health`  | Health check, also used by the Docker healthcheck       |
| GET    | `/hello`   | Simple test endpoint                                    |
| POST   | `/predict` | Rule-based sentiment classification, JSON body           |
| GET    | `/error`   | Deliberately returns HTTP 500, for testing the setup    |
| GET    | `/metrics` | Metrics in Prometheus format                            |

Example:

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "This is a great application"}'
```

```json
{
  "text": "This is a great application",
  "sentiment": "positive",
  "characters": 27,
  "method": "Local rule-based sentiment classification"
}
```

## Metrics

The app exports four metrics. Requests to `/metrics` itself are excluded from measurement.

| Metric                         | Type      | Description                                                             |
|--------------------------------|-----------|-------------------------------------------------------------------------|
| `http_requests_total`          | Counter   | Total requests, labeled by `method`, `endpoint` and `status`            |
| `http_errors_total`            | Counter   | Requests answered with HTTP status 400 or higher                        |
| `http_request_duration_seconds`| Histogram | Request handling time in seconds                                        |
| `ai_predictions_total`         | Counter   | Sentiment classifications, labeled by result (`positive`/`negative`/`neutral`) |

## Grafana dashboard

Prometheus and the dashboard are provisioned from files in this repo, so there is nothing to set up by hand: the datasource is added automatically and the dashboard loads on first start. It shows total requests, error count, requests per second, average response time, AI classification count and app availability (`up`). It refreshes every 5 seconds over a 15 minute window.

Two deliberate conveniences to be aware of: anonymous read-only access is enabled, and the default `admin`/`admin` credentials are unchanged. Both are fine on localhost and wrong anywhere else. Change the credentials and disable anonymous access before exposing any of these ports.

## Running the tests

The tests use FastAPI's `TestClient`, which needs `httpx`:

```bash
python -m venv .venv
source .venv/bin/activate      # .venv\Scripts\activate on Windows
pip install -r app/requirements.txt pytest httpx
python -m pytest tests -q
```

## Project structure

```
.
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app, metrics middleware, endpoints
│   └── requirements.txt
├── grafana/
│   ├── dashboards/
│   │   └── monitoring-dashboard.json
│   └── provisioning/
│       ├── dashboards/dashboard.yml
│       └── datasources/datasource.yml
├── prometheus/
│   └── prometheus.yml
├── screenshots/                 # images used in this README
├── tests/
│   └── test_app.py
├── .dockerignore
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── LICENSE
└── README.md
```

## Limitations

- Local demo, not a production setup. Docker Compose does not provide scaling, scheduling or high availability.
- No alerting. Prometheus collects and Grafana draws, but nothing notifies you. You would add Alertmanager for that.
- Logs go to stdout only. There is no centralized store such as Loki or an ELK stack.
- The sentiment classifier is keyword matching against small built-in word lists. It is not a trained model and does not understand context, negation or sarcasm.
- Application metrics live in memory and reset on container restart. Prometheus samples persist in the `prometheus-data` volume until `docker compose down -v`.

## License

MIT, see [LICENSE](LICENSE).

