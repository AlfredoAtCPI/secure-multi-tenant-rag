from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str
    jwt_secret: str = "change-me-in-production"
    database_url: str = "postgresql://postgres:password@localhost:5432/rag_db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
