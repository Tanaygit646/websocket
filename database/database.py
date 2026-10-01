from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker,DeclarativeBase
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL=os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)

sessionlocal = sessionmaker(
    bind=engine,autoflush=False,autocommit=False
)

class Base(DeclarativeBase):
    pass

def get_db():
    db=sessionlocal()
    try:
        yield db
    finally:
        db.close