import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool
from dotenv import load_dotenv

load_dotenv()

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
    DB_PORT = _get_env("DB_PORT", "PGPORT", "port")
    DB_NAME = _get_env("DB_NAME", "POSTGRES_DB", "PGDATABASE", "dbname")
    DB_SSLMODE = os.getenv("DB_SSLMODE", "require")

    missing = [name for name, val in (
        ("DB_USER", DB_USER),
        ("DB_PASSWORD", DB_PASSWORD),
        ("DB_HOST", DB_HOST),
        ("DB_NAME", DB_NAME),
    ) if not val]

    if missing:
        raise RuntimeError(
            "Missing required database environment variables: " + ", ".join(missing)
        )

    port_segment = ""
    if DB_PORT:
        try:
            int(DB_PORT)
            port_segment = f":{DB_PORT}"
        except ValueError:
            raise RuntimeError("DB_PORT must be an integer when set")

    DATABASE_URL = (
        f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}{port_segment}/{DB_NAME}"
        f"?sslmode={DB_SSLMODE}"
    )

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
