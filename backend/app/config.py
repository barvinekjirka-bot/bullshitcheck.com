from pydantic import BaseSettings


class Settings(BaseSettings):
    app_name: str = "bullhshitcheck.com"
    env: str = "dev"
    secret_key: str = "dev-secret-change"
    access_token_expire_minutes: int = 60 * 8
    allowed_origins: str = "*"
    upload_dir: str = "uploads"
    openai_api_key: str | None = None
    openai_model: str = "gpt-5.2"
    evidence_source_keywords: str = ""
    evidence_source_id_patterns: str = ""
    evidence_time_patterns: str = ""

    class Config:
        env_file = (".env", ".env.local")


settings = Settings()
