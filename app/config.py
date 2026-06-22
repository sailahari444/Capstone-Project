from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://copilot:copilot@localhost:5432/copilot"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embed_dim: int = 384
    data_dir: str = "./data"
    top_k: int = 5


settings = Settings()
