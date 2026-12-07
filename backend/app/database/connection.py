from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base,sessionmaker
from app.config import DATABASE_URL
#Create database engine
engine=create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread":False}
)
#Create database sessions
SessionLocal=sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)
#Base class for all database models
Base=declarative_base()
#Dependency for FastAPI database sessions
def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()