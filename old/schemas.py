# File: schemas.py

from pydantic import BaseModel
from datetime import date

# Model สำหรับข้อมูลการสแกนที่รับจาก Client
class ScanData(BaseModel):
    ibarcode: str
    itote: str
    idate: str  # รับเป็น DD/MM/YYYY string
    izone: str

# Model สำหรับ Token ที่จะส่งกลับไปให้ Client ตอน Login
class Token(BaseModel):
    access_token: str
    token_type: str

# Model สำหรับข้อมูล User (ใช้ภายใน)
class User(BaseModel):
    username: str

class UserInDB(User):
    hashed_password: str