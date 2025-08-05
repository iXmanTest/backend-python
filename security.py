# File: security.py

import os
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from dotenv import load_dotenv

load_dotenv()

# --- Password Hashing ---
# เราจะสมมติว่ารหัสผ่านใน DB ไม่ได้ถูก hash (ตามโปรเจคเดิม)
# แต่ในชีวิตจริงควรใช้ pwd_context.hash(password) เพื่อสร้าง hash
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, stored_password):
    # ในโปรเจคนี้ เราเปรียบเทียบ plain text ตามโค้ดเดิม
    # ในโปรเจคจริงควรใช้: return pwd_context.verify(plain_password, hashed_password)
    return plain_password == stored_password

# --- JWT Handling ---
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt