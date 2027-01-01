from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "NusaDB"
    database_url: str = "postgresql+psycopg2://nusadb:nusadb@localhost:5432/nusadb"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    rate_limit_per_minute: int = 60

    # Lapisan AI (text-to-SQL). Kosong = fitur AI nonaktif.
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "claude-unlimited_combo"


settings = Settings()
