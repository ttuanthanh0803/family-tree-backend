from typing import Literal

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Family Tree API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    LOG_LEVEL: str = "INFO"

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_SERVER: str
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str
    SQL_ECHO: bool = False
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    AUTH_COOKIE_NAME: str = "auth_token"
    AUTH_COOKIE_PATH: str = "/"
    AUTH_COOKIE_DOMAIN: str | None = None
    AUTH_COOKIE_SECURE: bool = False
    AUTH_COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"

    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    ARANGO_HOSTS: str = "http://localhost:8529"
    ARANGO_DATABASE: str = "family_tree_graph"
    ARANGO_USERNAME: str = "root"
    ARANGO_PASSWORD: str = "openSesame"
    ARANGO_GRAPH_NAME: str = "family_tree"
    ARANGO_BOOTSTRAP: bool = True

    ARANGO_PERSONS_COLLECTION: str = "persons"
    ARANGO_CLAN_REFS_COLLECTION: str = "clan_refs"
    ARANGO_KINSHIPS_COLLECTION: str = "kinships"
    ARANGO_AFFILIATIONS_COLLECTION: str = "person_clan_affiliations"
    ARANGO_ALIASES_COLLECTION: str = "person_aliases"
    ARANGO_MERGE_CANDIDATES_COLLECTION: str = "merge_candidates"
    ARANGO_CUSTOM_EVENTS_COLLECTION: str = "custom_events"

    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def async_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def auth_cookie_max_age_seconds(self) -> int:
        return self.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    @computed_field  # type: ignore[prop-decorator]
    @property
    def arango_hosts_list(self) -> list[str]:
        return [
            host.strip()
            for host in self.ARANGO_HOSTS.split(",")
            if host.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=True, extra="ignore"
    )


settings = Settings()
