# API Reference

The FastAPI service publishes interactive OpenAPI documentation at `/docs` and a machine-readable schema at `/openapi.json`.

## Health and version

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Reports API, database, model and optional-provider status. |
| `GET` | `/version` | Reports application/API version, Git commit SHA and model/dataset version. |

## Prediction and explanation

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/predict` | Validates an order and estimates delivery duration. If model inference fails, the response identifies the transparent heuristic fallback in `prediction_method`. |
| `POST` | `/explain` | Returns model contributors, or an explicitly labeled fallback-condition breakdown if model attribution is unavailable. |
| `POST` | `/agent/analyze` | Runs the deterministic operations supervisor for a validated order. |

`/predict` accepts city, state, zone, distance, preparation time, timestamp, weather, temperature, rainfall, traffic, rider rating/workload, vehicle, festival flag and optional route duration. Numeric ranges and categorical values are validated by Pydantic. Invalid requests return HTTP 422.

## Locations and routing

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/locations/cities?state=Karnataka` | Finds mapped city/town results for an Indian state/UT. |
| `GET` | `/locations/search?q=...` | Geocodes an Indian address, locality or landmark. |
| `GET` | `/locations/places?latitude=...&longitude=...&category=restaurant` | Lists mapped restaurants/hotels; `radius_m` is bounded from 500 to 8,000. Optional Google Places text search supports `location` and `page_token`. |
| `GET` | `/locations/restaurants?latitude=...&longitude=...` | Compatibility endpoint for restaurant lookup. |
| `POST` | `/routing/route` | Requests a road route; identifies straight-line fallback separately when road providers fail. |

Location and routing results are best effort and should be attributed to their provider. A straight-line fallback is not a road route and must not be presented as a road ETA.

## Analytics and assistant

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/analytics/overview`, `/analytics/live`, `/analytics/delays`, `/analytics/festival`, `/analytics/model`, `/analytics/riders` | Historical-order summaries and model metadata. Overview includes chart aggregates for the operations dashboard. |
| `GET` | `/analytics/provenance` | Counts public-source, synthetic, and unknown-source historical orders separately. |
| `GET` | `/analytics/orders?limit=100&offset=0&search=...` | Returns a paginated historical-order slice including source provenance. |
| `POST` | `/chat` | Answers supported operations questions from the available dataset. |

Analytics use PostgreSQL when available and a cached bundled/generated CSV fallback otherwise. Historical orders are not active customer orders. The public restaurant directory returns community-mapped business listings, not delivery transactions.
