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
