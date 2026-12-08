from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings
import os

engine = create_engine(
    settings.DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from app.schema_upgrade import upgrade_sqlite_boq_stale
    Base.metadata.create_all(bind=engine)
    upgrade_sqlite_boq_stale(engine)
    db = SessionLocal()
    from app.models.models import Drawing
    from scripts.seed_demo import seed_demo_project
    try:
        if db.query(Drawing).first() is None:
            seed_demo_project(db)
    except Exception as e:
        print("Error during seed:", e)
    finally:
        db.close()
