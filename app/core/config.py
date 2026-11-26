from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "SupplySync Autonomous Agent"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = "postgresql://supplysync:supplysync_pass@db:5432/supplysync_db"
    OPENAI_API_KEY: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
