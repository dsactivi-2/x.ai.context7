from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config import AppConfig


logger = logging.getLogger(__name__)

Base = declarative_base()


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String, index=True)
    customer_phone = Column(String, nullable=True)
    appointment_time = Column(String)
    status = Column(String, default="pending")  # pending, confirmed, completed, cancelled
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    confirmed_by_agent = Column(Boolean, default=False)


class CallRecord(Base):
    __tablename__ = "call_records"

    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String, unique=True, index=True)
    customer_name = Column(String, nullable=True)
    customer_phone = Column(String, nullable=True)
    duration_seconds = Column(Float)
    appointment_booked = Column(Boolean, default=False)
    call_status = Column(String)  # completed, failed, cancelled
    transcript = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DatabaseManager:
    def __init__(self, database_url: str) -> None:
        connect_args = {"check_same_thread": False} if "sqlite" in database_url else {}
        self.engine = create_engine(
            database_url,
            echo=AppConfig.db.echo,
            pool_size=AppConfig.db.pool_size,
            max_overflow=AppConfig.db.max_overflow,
            connect_args=connect_args,
        )
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self._init_db()

    def _init_db(self) -> None:
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database initialized")
        except Exception as exc:
            logger.error("Database init error: %s", exc)
            raise

    def get_session(self):
        return self.SessionLocal()

_db_manager: DatabaseManager | None = None
_db_url: str | None = None


def get_db_manager() -> DatabaseManager:
    global _db_manager, _db_url
    current_url = AppConfig.db().url
    if _db_manager is None or _db_url != current_url:
        _db_url = current_url
        _db_manager = DatabaseManager(database_url=current_url)
    return _db_manager
