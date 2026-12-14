# Runbook

## Start locally

1. Create `.env` from `.env.example`.
2. Install requirements.
3. Generate 5,000 sample rows for a lightweight run.
4. Run split, training, and prediction scripts.
5. Start the API and Streamlit.

## Database

```powershell
docker compose up -d postgres
```

Load `sql/schema.sql` and `sql/indexes.sql` using a PostgreSQL client. Use parameterized repository methods for application queries.

Load validated order history after the schema is present:

```powershell
python scripts/load_postgres.py --input data/processed/orders.csv
```

## Common errors

- `Model artifact missing`: run `python scripts/train_models.py`.
- Database unavailable: prediction and CSV analytics still operate.
- External API failure: API clients return unavailable states and never fabricate values.
