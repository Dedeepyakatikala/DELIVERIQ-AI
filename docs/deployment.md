# Public Deployment

## Recommended architecture

Deploy two public services:

1. FastAPI backend as a Docker web service.
2. Streamlit dashboard as a separate Docker web service.

The dashboard receives `API_BASE_URL` from its environment or Streamlit secrets.

## Option A: Render

1. Create a GitHub repository and push this project.
2. In Render, create a new Blueprint and select the repository.
3. Render will read `render.yaml` and create:
   - `deliveriq-api`
   - `deliveriq-dashboard`
4. Set `DATABASE_URL` if PostgreSQL is available. It is optional.
5. Set `GROQ_API_KEY` only if Groq natural-language formatting is required.
6. Deploy the API first, then deploy or redeploy the dashboard.
7. Open the dashboard service URL and verify:
   - `/health` reports model `available`.
   - `/analytics/overview` returns rows.
   - Prediction works.
   - The routing endpoint works or returns an unavailable state gracefully.

The `/version` endpoint uses `RENDER_GIT_COMMIT` when supplied by the host, otherwise `GIT_COMMIT`, then a local Git checkout. The container image does not include `.git`.

## Option B: Streamlit Community Cloud

1. Push the repository to GitHub.
2. Create a Streamlit Community Cloud app using `app.py`.
3. Add this secret:

```toml
API_BASE_URL = "https://your-fastapi-service.example"
```

4. Deploy the FastAPI backend separately on Render, Railway, or another Docker host.

## Hosted PostgreSQL

Set `DATABASE_URL` using the hosted PostgreSQL format:

```text
postgresql+psycopg://user:password@host:5432/database
```

The demo works without PostgreSQL, using the bundled processed CSV. A PostgreSQL database is required for multi-user persistent records and live transactional order ingestion.

## Optional keys

- `GROQ_API_KEY`: optional language formatting.
- `GOOGLE_PLACES_API_KEY`: optional restaurant/hotel lookup.
- `OPENROUTESERVICE_API_KEY`: optional enhanced routing.
- `TOMTOM_API_KEY`: optional live traffic.
- `LLM_API_KEY`: reserved for a compatible custom OpenAI-style endpoint.

No key is required for the baseline demo.

## Before public submission

- Remove or rotate local secrets.
- Verify `.env` is ignored.
- Verify model and demo data are present in the repository or downloaded during startup.
- Run `pytest -q`.
- Test the public API health endpoint.
- Test prediction and routing from a device outside the local network.
- Record the actual public URLs only after verification.
