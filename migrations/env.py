"""Ambiente de migrações do Alembic."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from dataflow.adapters.persistence.modelos import Base
from dataflow.infrastructure.configuracao import settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option(
    "sqlalchemy.url",
    settings.url_banco_dados.render_as_string(hide_password=False).replace("%", "%%"),
)
target_metadata = Base.metadata


def executar_migracoes_offline() -> None:
    """Executa migrações sem criar um mecanismo de conexão."""
    context.configure(
        url=settings.url_banco_dados.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def executar_migracoes_online() -> None:
    """Executa migrações usando uma conexão com o banco."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    executar_migracoes_offline()
else:
    executar_migracoes_online()
