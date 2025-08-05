# File: database.py

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# สร้าง Engine สำหรับเชื่อมต่อฐานข้อมูล
# pool_pre_ping=True เพื่อเช็คการเชื่อมต่อก่อนใช้งาน
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# สร้าง SessionLocal class สำหรับสร้าง session ไปยัง DB
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependency ที่จะถูกใช้ใน API routes เพื่อ get database connection
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()