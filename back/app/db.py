from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine, select

from .settings import settings


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_recycle=settings.db_pool_recycle,
    connect_args={"connect_timeout": settings.db_connect_timeout},
    hide_parameters=True,
)

# Keep schema DDL and advisory locks off Neon/PgBouncer's transaction-pooled
# endpoint. Set MIGRATION_DATABASE_URL to Neon’s direct connection URL.
migration_engine = create_engine(
    settings.migration_database_url,
    pool_pre_ping=True,
    pool_size=1,
    max_overflow=0,
    pool_timeout=settings.db_pool_timeout,
    pool_recycle=settings.db_pool_recycle,
    connect_args={"connect_timeout": settings.db_connect_timeout},
    hide_parameters=True,
)


def create_db_and_tables() -> None:
    if settings.is_production:
        raise RuntimeError("Production schema changes must use python -m app.migrate")
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session


def check_db_connection() -> None:
    """
    Raises if the DB is not reachable or credentials/DB name are wrong.
    """
    with Session(engine) as session:
        session.exec(select(1)).first()

