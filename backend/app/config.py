from pydantic import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Planning Firefighter Copilot"
    env: str = "dev"
    secret_key: str = "dev-secret-change"
    access_token_expire_minutes: int = 60 * 8
    allowed_origins: str = "*"
    upload_dir: str = "uploads"

    class Config:
        env_file = ".env"


settings = Settings()
