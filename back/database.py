from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./app.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False, 
    future=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True
)

Base = declarative_base()

class DeviceDB(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(30), nullable=False, index=True)
    device_type = Column(String(20), nullable=False)
    room = Column(String(20), nullable=False, index=True)
    is_on = Column(Boolean, default=False, nullable=False)
    setting_value = Column(Integer, default=26, nullable=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()  