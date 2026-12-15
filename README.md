# DeliverIQ AI

**Tagline:** Predict smarter. Deliver faster. Understand every delay.

DeliverIQ AI is an end-to-end food delivery delay prediction platform. It combines chronological machine-learning evaluation, FastAPI services, PostgreSQL analytics, a TF-IDF RAG knowledge agent, controlled agent orchestration, and a Streamlit operations dashboard.

The dashboard includes an **ETA Planner**, **Operations Intelligence**, and a **Public Restaurant Directory**. The bundled order history is synthetic and is labelled as such; ETA results are estimates, not placed orders. The directory uses public OpenStreetMap business listings, which are not delivery transactions. Live dispatch, customer orders, courier GPS, and live traffic/weather feeds require separate production integrations and are not represented as connected.

The **Predict Delivery Time** workspace can search Indian cities/addresses, list restaurants or hotels near the selected city, load additional results, route from a chosen place to a customer destination, and use routed distance/time in the ETA model. Set `GOOGLE_PLACES_API_KEY` in the untracked `.env` to use Google Places text search; it returns relevant results in pages of up to 20, with up to 60 results per query. Google requires an enabled billing account and a restricted API key. Google Places results link to directions in Google Maps; they are not drawn on the app's OpenStreetMap map. Without a Google key, place search uses Photon and Overpass, whose OSM coverage can be incomplete and whose public services are best effort. No search provider guarantees a literally exhaustive list of every business in a city. Routing uses OpenRouteService when configured and falls back to the public OSRM endpoint. For a public deployment with regular traffic, configure commercial/self-hosted providers and respect their terms.

Location input supports any Indian city or town plus every state and union territory. The seeded generator now covers a representative city in each state/UT. Since the synthetic delivery-time formula is driven by route, preparation, weather, and traffic rather than city identity, the model uses those operational conditions to estimate across locations. Regenerate the dataset and retrain after pulling this change so your model artifact includes the expanded locations.

## Previously measured results

**No valid current sealed-test score is committed yet.** The numbers below are historical results from the original 5,000-row, three-city synthetic dataset (`synthetic-v1`). Its sealed-test feature file contained the target column, so these results are invalid for submission and must not be presented as a clean sealed-test score. Run the pipeline below and commit its refreshed evaluation and predictions before submitting.

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Median baseline | 11.5765 | 14.8069 | -0.0113 |
| Random Forest | 5.2151 | 6.5388 | 0.8028 |
| HistGradientBoosting | 4.6739 | 5.8683 | 0.8412 |

HistGradientBoosting was selected in that earlier run. The metrics remain for historical reference only.

## Quick start

Run the complete local stack (PostgreSQL, API and dashboard) with:

```powershell
.\scripts\run_local.ps1
```

Open `http://localhost:8501`; FastAPI documentation is at `http://localhost:8000/docs`. Compose initializes PostgreSQL, applies the schema and migrations, and loads the bundled order CSV. Historical Orders and Data Intelligence display the active database count when PostgreSQL is available, with paginated browsing; otherwise they report the local CSV count. Dashboard charts query aggregate analytics instead of loading the entire CSV in the browser process. The script passes the current Git commit into the container for `/version`.

## Reproduce the hackathon pipeline

In a Python 3.11 environment with pinned requirements installed, run one command to generate 500,000 orders, seal the latest 15% chronologically before training, train and compare models, evaluate once beside a median baseline and festival-shift slice, then write the required predictions file:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/prepare_submission.py --rows 500000 --seed 42
```

The dashboard count changes only after the generated file has been loaded by the active API/database. For the local Compose stack, stop the stack after generating a replacement dataset, clear its local database volume (this deletes that local database), and rebuild so its loader imports all 500,000 rows:

```powershell
docker compose down -v
docker compose up --build
```

The pipeline updates `docs/model_comparison.md`, `docs/sealed_test_evaluation.json` and `data/predictions/sealed_test_predictions.csv`. Inspect and commit these outputs from the same run. Sealed labels remain in ignored `data/splits/` and must not be committed. Generated records are synthetic; they do not constitute 500,000 real customer deliveries or public-source orders.

Start the API in one terminal:

```powershell
uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Start the dashboard in a second terminal:

```powershell
streamlit run app.py
```

Open the Streamlit URL printed in the second terminal. Complete the data and training commands first so a model artifact and sample analytics are available.

### API connection troubleshooting

The dashboard reads `API_BASE_URL` from Streamlit secrets first, then the process environment, and otherwise uses `http://127.0.0.1:8000`. If a `localhost.run` tunnel expires, the local dashboard tries the local API once and shows a setup error if that API is not running. For a hosted dashboard, set `API_BASE_URL` to the active public FastAPI service URL; a local `127.0.0.1` address only works when both processes run on the same machine.

## Architecture

- Frontend: Streamlit and Plotly
- API: FastAPI and Pydantic
- ML: Scikit-learn preprocessing and regression models
- Database: PostgreSQL with SQLAlchemy
- RAG: TF-IDF over project documentation
- Agents: deterministic supervisor, data, prediction, explanation, operations, and knowledge workflows
- External integrations: Open-Meteo, OpenRouteService/OSRM, and optional TomTom

## Major scripts

- `scripts/generate_synthetic_data.py`: fixed-seed realistic synthetic orders
- `scripts/create_temporal_split.py`: chronological train/validation/sealed-test split
- `scripts/verify_split_integrity.py`: timestamp and order-ID overlap checks
- `scripts/train_models.py`: baseline and candidate model training
- `scripts/evaluate_sealed_test.py`: one-pass sealed-test evaluation
- `scripts/generate_test_predictions.py`: required predictions CSV

## Public deployment

The repository includes Render configuration for separate API and Streamlit services:

- `Dockerfile` builds the FastAPI API.
- `Dockerfile.streamlit` builds the Streamlit dashboard.
- `render.yaml` declares both services.
- Model artifacts and a 500,000-row synthetic CSV are bundled for startup and reproducible local analytics.

PostgreSQL is included in the Docker Compose stack. Hosted deployments need a PostgreSQL service and a `DATABASE_URL` to use database-backed analytics; if the database is unavailable, the API falls back to the bundled CSV and reports the active source. Public restaurant listings use community-maintained OpenStreetMap data and can be incomplete or unavailable.

Do not publish an external URL until it has been verified from a public browser. See `docs/deployment.md` for GitHub, Render, Streamlit Community Cloud, environment variables, and troubleshooting.

## Full-size pipeline

The submission pipeline defaults to 500,000 rows. Use `--rows 5000` for a quicker iteration, but use 500,000 for the required data-layer benchmark. Synthetic observations are not real customer transactions.

## Database

Start PostgreSQL with `docker compose up -d postgres`, apply the schema and indexes, then load the wide CSV:

```powershell
psql "postgresql://deliveriq@127.0.0.1:5432/deliveriq" -f sql/schema.sql
psql "postgresql://deliveriq@127.0.0.1:5432/deliveriq" -f sql/indexes.sql
python scripts/load_postgres.py --input data/processed/orders.csv
```

The loader validates rows and maps the CSV into zone, restaurant, rider, and orders tables. Existing databases apply `sql/migrations/001_weather_source.sql`, `sql/migrations/002_rider_history_index.sql`, and `sql/migrations/003_festival_shift.sql` once. Run `python scripts/export_sql_features.py` to execute the past-only rider and zone windows into operational-analysis CSVs. Run `python scripts/benchmark_postgres.py` after loading at least 500,000 rows to save actual before/after query plans under `docs/database/query_plans/`. Run `python scripts/check_schema_evolution.py` after applying the additive migration and reloading data. Do not claim index gains until the saved plans confirm them. Partitioning is documented as optional stretch and is not claimed as active.

The loader skips existing order IDs. If you generated a new dataset and want a clean PostgreSQL benchmark, first stop the local stack and remove its local named volume with `docker compose down -v` (this deletes that local database), then run `docker compose up --build` to initialize and load the new CSV.

## Problem-statement coverage

- **Implemented:** seeded synthetic orders; typed normalized PostgreSQL schema and loader; temporal split logic; baseline plus two candidate models; FastAPI/Streamlit; health/version and OpenAPI; feature, split and API smoke tests; Dockerfiles, Compose and CI.
- **Generated by the documented evaluation/database commands:** valid sealed-test metrics beside a median baseline, second-year festival-shift comparison, subgroup error report, predictions CSV, SQL rolling-feature exports, and PostgreSQL query-plan JSON. Query-plan JSON requires a loaded 500,000-row PostgreSQL table and a separate benchmark run. The historic checked-in metrics are marked invalid and are not a substitute for regenerated outputs.
- **Optional stretch:** monthly partitioning is documented but not applied. Live key-value feature serving is not implemented. SQL rolling features are exported for historical operations analysis, not served as live prediction features.

See [API reference](docs/api_reference.md), [data model](docs/data_model.md), [evaluation](docs/evaluation.md), [error analysis](docs/error_analysis.md), [operations recommendations](docs/operations_recommendations.md), [database performance](docs/database_performance.md), [runbook](docs/runbook.md), and [limitations](docs/limitations.md).

## Team contributions

Replace this template with actual team member names and repository work before submitting. Do not claim work that is not visible in commit history.

| Member | GitHub account | Work owned |
|---|---|---|
| Member 1 | TODO | TODO |
| Member 2 | TODO | TODO |
| Member 3 | TODO | TODO |

## Deployment

The included `Dockerfile` starts the FastAPI backend. `render.yaml` provides a Render service template. Set `DATABASE_URL`, `API_BASE_URL`, optional routing/weather/traffic keys, and model artifact paths through environment variables. No key is required for core predictions or chat.
