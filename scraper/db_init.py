from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config.settings import DATABASE_URL
from scraper.models import Base

def init_db():
    engine=create_engine(DATABASE_URL,echo=False)
    Base.metadata.create_all(bind=engine)
    return engine

def get_db_session(engine):
    SessionLocal=sessionmaker(bind=engine,expire_on_commit=False)
    return SessionLocal()
