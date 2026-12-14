import logging
import os
import time
from app.core.env_file import load_env_file
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker, declarative_base
 
logger = logging.getLogger("app.database")
 
# Load this environment's settings file (backend/.env locally; APP_ENV picks .env.dev / .env.uat /
# .env.prod; all gitignored) before reading DATABASE_URL — so a local
# password doesn't need to be typed into a terminal or committed anywhere. See .env.example.
load_env_file()
 
# Fallback to standard local MySQL connection if not in env
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:root@localhost:3306/mahindra_i2p")
 
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
 
Base = declarative_base()
 
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
 
 
def wait_for_connection(attempts: int = 5, delay_seconds: float = 2.0) -> None:
    """Opens and closes one connection before the app accepts traffic, retrying briefly.
 
    On a cold Cloud Run instance the egress network path isn't always ready on the very first
    attempt; without this, the first real request's connection attempt is the one that eats the
    failure. Logs and gives up quietly if the database stays unreachable: requests afterward still
    get a clean 503 (see the OperationalError handler in app/main.py) instead of crashing startup.
    """
    for attempt in range(1, attempts + 1):
        try:
            with engine.connect():
                return
        except OperationalError as exc:
            if attempt == attempts:
                logger.error("Database still unreachable after %s attempts: %s", attempts, exc)
            else:
                logger.warning("Database not reachable yet (attempt %s/%s): %s", attempt, attempts, exc)
                time.sleep(delay_seconds)