"""Configuração do DataFlow obtida do ambiente."""

from decimal import Decimal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Configurações de conexão ao banco para ambientes locais e contêineres."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_host: str = Field(default="localhost", validation_alias="DB_HOST")
    db_port: int = Field(default=5432, validation_alias="DB_PORT")
    db_name: str = Field(default="dataflow", validation_alias="POSTGRES_DB")
    db_user: str = Field(default="dataflow", validation_alias="POSTGRES_USER")
    db_password: str = Field(
        default="dataflow-local-only", validation_alias="POSTGRES_PASSWORD"
    )
    alerta_queda_receita_percentual: Decimal = Field(
        default=Decimal("20"),
        gt=0,
        le=100,
        validation_alias="ALERTA_QUEDA_RECEITA_PERCENTUAL",
    )

    @property
    def url_banco_dados(self) -> URL:
        """Monta uma URL PostgreSQL escapada a partir das configurações."""
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


settings = Settings()
