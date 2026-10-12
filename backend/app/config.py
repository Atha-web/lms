from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="LMS_", extra="ignore")

    database_url: str = "sqlite:///./lms.db"  # PostgreSQL in production: postgresql+psycopg://...
    secret_key: str = "dev-secret-change-me-this-is-not-for-production"
    access_token_minutes: int = 60 * 24
    cors_origins: list[str] = ["http://localhost:3000"]

    # LLM providers are optional; without a key the tutor uses the deterministic fallback.
    gemini_api_key: str | None = None
    anthropic_api_key: str | None = None
    llm_provider: str = "none"  # none | gemini | anthropic


    otp_dev_mode: bool = True  # returns OTP in API response; disable with a real SMS gateway


settings = Settings()
