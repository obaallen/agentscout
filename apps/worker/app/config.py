from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    worker_shared_secret: str
    openai_api_key: str = ""
    tavily_api_key: str = ""
    model_small: str = "gpt-4o-mini"
    model_large: str = "gpt-4.1"
    max_companies_per_run: int = 50
    outreach_top_n: int = 10

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
