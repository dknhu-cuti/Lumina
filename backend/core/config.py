from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    FAST_MODEL: str = "SaoLa4-small"
    PREMIUM_MODEL: str = "SaoLa4-medium"
    FPT_AI_API_KEY: str = ""
    FPT_AI_BASE_URL: str = "https://api.fpt.ai/v1"
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/thaucam_db"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
