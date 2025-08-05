# File: schemas.py

from pydantic import BaseModel, Field
from typing import List, Dict, Any

# ----------------- Models สำหรับ Request Body -----------------

# Model สำหรับข้อมูลการสแกนที่รับจาก Client
class ScanData(BaseModel):
    ibarcode: str
    itote: str
    idate: str
    izone: str

# ----------------- Models สำหรับ Response Body -----------------

# Model สำหรับ Token ที่จะส่งกลับไปให้ Client ตอน Login
class Token(BaseModel):
    access_token: str
    token_type: str

# Model สำหรับ Response ของ /api/iscan (เพิ่มเข้ามาใหม่)
# เพื่อให้เอกสาร API ชัดเจนและมีการตรวจสอบข้อมูลก่อนส่งกลับ
class ScanResponse(BaseModel):
    # กำหนดว่า idata ต้องเป็น List ของ Dictionary เสมอ
    idata: List[Dict[str, Any]] = Field(
        ..., 
        description="List of scan results. Will be an empty list if no results are found."
    )

# ----------------- Models สำหรับใช้งานภายใน -----------------

# Model สำหรับข้อมูล User ทั่วไป
class User(BaseModel):
    username: str

# Model สำหรับข้อมูล User ที่ดึงมาจาก DB พร้อมรหัสผ่าน
class UserInDB(User):
    # ชื่อ field 'password' ตรงกับ key ที่ใช้ใน crud.py
    password: str