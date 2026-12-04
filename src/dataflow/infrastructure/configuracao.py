"""Environment-backed DataFlow configuration."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Database connection settings for local and container environments."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_host: str = Field(default="localhost", validation_alias="DB_HOST")
    db_port: int = Field(default=5432, validation_alias="DB_PORT")
    db_name: str = Field(default="dataflow", validation_alias="POSTGRES_DB")
    db_user: str = Field(default="dataflow", validation_alias="POSTGRES_USER")
    db_password: str = Field(
        default="dataflow-local-only", validation_alias="POSTGRES_PASSWORD"
    )

    @property
    def database_url(self) -> URL:
        """Build a properly escaped PostgreSQL URL from individual settings."""
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


settings = Settings()
