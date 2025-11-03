import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
from dotenv import load_dotenv

load_dotenv()

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    def _get_env(*names):
        for n in names:
            v = os.getenv(n)
            if v:
                return v
        return None

    DB_USER = _get_env("DB_USER", "POSTGRES_USER", "PGUSER", "user", "username")
    DB_PASSWORD = _get_env("DB_PASSWORD", "POSTGRES_PASSWORD", "PGPASSWORD", "password")
    DB_HOST = _get_env("DB_HOST", "HOST", "host")
    DB_PORT = _get_env("DB_PORT", "PGPORT", "port", "5432")
    DB_NAME = _get_env("DB_NAME", "POSTGRES_DB", "PGDATABASE", "dbname")
    DB_SSLMODE = os.getenv("DB_SSLMODE", "require")

    if not all([DB_USER, DB_PASSWORD, DB_HOST, DB_NAME]):
        missing = [n for n, v in (("DB_USER", DB_USER),
                                  ("DB_PASSWORD", DB_PASSWORD),
                                  ("DB_HOST", DB_HOST),
                                  ("DB_NAME", DB_NAME)) if not v]
        raise RuntimeError(f"❌ Faltan variables de entorno requeridas: {', '.join(missing)}")

    DATABASE_URL = (
        f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        f"?sslmode={DB_SSLMODE}"
    )

config.set_main_option("sqlalchemy.url", DATABASE_URL)

# --- Importar modelos y metadatos ---
from db.db import Base
from db.models import user_model, event_model, stats_model, guide_model 
target_metadata = Base.metadata

# --- Funciones de ejecución de migraciones ---
def run_migrations_offline() -> None:
    """Ejecuta migraciones en modo 'offline'."""
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Ejecuta migraciones en modo 'online'."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool, 
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
