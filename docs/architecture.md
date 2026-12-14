# Architecture

## Runtime flow

```mermaid
flowchart LR
  UI[Streamlit] --> API[FastAPI]
  API --> Data[Data validation]
  Data --> Features[Prediction features]
  Features --> Model[Scikit-learn regression]
  Model --> Explain[Attribution]
  API --> Agents[Supervisor agents]
  Agents --> RAG[TF-IDF retrieval]
  API --> DB[(PostgreSQL)]
```

The model is loaded from a joblib artifact. External weather, routing, and traffic integrations are optional. PostgreSQL is optional for core prediction; the API and dashboard fall back to CSV analytics and explicit unavailable states.

## Offline and live feature paths

Training uses the chronological CSV split. SQL rider/zone rolling windows are materialized by `scripts/export_sql_features.py` for historical operations analysis and use preceding-only frames. They are deliberately not fed into model serving until a fresh, transactionally consistent live feature path is configured. Prediction requests validate inputs; if model inference fails, `/predict` returns a clearly identified rule-based estimate and the service logs the model failure.
