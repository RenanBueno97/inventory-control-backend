from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Estoque API"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://estoque:estoque@localhost:5432/estoque"
    # Sync URL for Alembic (derived if not set)
    database_url_sync: str | None = None

    jwt_secret: str = "change-me-in-production-use-long-random-string"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # First admin bootstrap when DB has no users (optional). Env: BOOTSTRAP_ADMIN_EMAIL, BOOTSTRAP_ADMIN_PASSWORD
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None

    @property
    def sqlalchemy_database_url(self) -> str:
        return self.database_url

    @property
    def alembic_sync_url(self) -> str:
        if self.database_url_sync:
            return self.database_url_sync
        u = self.database_url
        if "+asyncpg" in u:
            return u.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
        return u


@lru_cache
def get_settings() -> Settings:
    return Settings()
