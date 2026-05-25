from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    hospital_api_url: str = "https://hospital-directory.onrender.com"
    semaphore_limit: int = 10
    max_csv_rows: int = 20


settings = Settings()
