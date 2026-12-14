# Limitations

- The bundled dataset is a small synthetic demo. The reproducible pipeline can generate 500,000 rows, but the current metrics remain invalid historical results until that pipeline is run and its refreshed outputs committed.
- Synthetic relationships are assumptions, not observed customer behavior.
- The later-year festival shift is intentionally synthetic; it tests evaluation code but does not estimate real festival effects.
- Public source licence and dimensions require manual verification before redistribution.
- Perturbation attribution is model attribution, not SHAP or causal impact where not implemented.
- PostgreSQL partitioning is documented but not claimed as active in this environment.
- SQL rolling features are exported for historical operations analysis; the API does not serve these aggregates as current live rider/zone features.
- External API responses depend on credentials and network availability.
- The public demo OSRM server is not a production routing guarantee.
