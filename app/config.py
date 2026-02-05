from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    finnhub_api_key: str = ""
    fmp_api_key: str = ""
    alphavantage_api_key: str = ""
    database_url: str = "sqlite:///./stock_picker.db"
    screener_schedule_hour: int = 6
    screener_schedule_minute: int = 30

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
