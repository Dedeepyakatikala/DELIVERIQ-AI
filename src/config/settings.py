from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    app_env: str = 'development'
    app_version: str = '0.1.0'
    api_host: str = '127.0.0.1'
    api_port: int = 8000
    database_url: str = 'postgresql+psycopg://deliveriq:deliveriq@127.0.0.1:5432/deliveriq'
    api_base_url: str = 'http://127.0.0.1:8000'
    open_meteo_base_url: str = 'https://api.open-meteo.com/v1'
    open_meteo_historical_url: str = 'https://archive-api.open-meteo.com/v1/archive'
    openrouteservice_api_key: str = ''
    ors_base_url: str = 'https://api.openrouteservice.org'
    tomtom_api_key: str = ''
    osrm_base_url: str = 'https://router.project-osrm.org'
    photon_base_url: str = 'https://photon.komoot.io'
    overpass_api_url: str = 'https://overpass-api.de/api/interpreter'
    google_places_api_key: str = ''
    llm_api_key: str = ''
    groq_api_key: str = ''
    groq_model: str = 'llama-3.3-70b-versatile'
    llm_api_url: str = ''
    llm_model: str = ''
    model_path: str = 'artifacts/models/delivery_time_model.joblib'
    preprocessor_path: str = 'artifacts/models/preprocessor.joblib'
    model_metadata_path: str = 'artifacts/models/model_metadata.json'


settings = Settings()
