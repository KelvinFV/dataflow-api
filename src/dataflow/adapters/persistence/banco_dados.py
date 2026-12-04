"""Mecanismo SQLAlchemy e dependência de sessão."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from dataflow.infrastructure.configuracao import settings

engine = create_engine(settings.url_banco_dados, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def obter_sessao() -> Iterator[Session]:
    """Fornece uma sessão do banco e sempre a fecha após o uso."""
    with SessionLocal() as session:
        yield session
