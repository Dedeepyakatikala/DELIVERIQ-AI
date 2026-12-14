# Runbook

## Start locally

1. Run `.scriptsun_local.ps1` for PostgreSQL, FastAPI and Streamlit at ports 5432, 8000 and 8501. The local database uses trust authentication bound to loopback only; do not reuse this local setting for a public database.
2. For a full hackathon reproduction (500,000 rows, clean split, train, sealed evaluation, predictions), run `python scripts/prepare_submission.py --rows 500000 --seed 42` in a Python environment with `requirements.txt` installed.
3. If using PostgreSQL analytics, load the generated history and export SQL features with the commands below.
4. Run `pytest -q` for feature/split/API smoke coverage. CI runs the test and lint checks on pushes and pull requests.

## Database

```powershell
docker compose up -d postgres
```

Load `sql/schema.sql` and `sql/indexes.sql` using a PostgreSQL client. Use parameterized repository methods for application queries.

For an existing database, apply migrations once:

```powershell
psql "postgresql://deliveriq@127.0.0.1:5432/deliveriq" -f sql/migrations/001_weather_source.sql
psql "postgresql://deliveriq@127.0.0.1:5432/deliveriq" -f sql/migrations/002_rider_history_index.sql
```

Load validated order history after the schema is present:

```powershell
python scripts/load_postgres.py --input data/processed/orders.csv
python scripts/export_sql_features.py
python scripts/benchmark_postgres.py
python scripts/check_schema_evolution.py
```

## Common errors

- `Model artifact missing`: run `python scripts/train_models.py`.
- Database unavailable: prediction and CSV analytics still operate.
- External API failure: API clients return unavailable states and never fabricate values.
