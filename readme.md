แน่นอนครับ! นี่คือการรวมไฟล์ทั้งหมดเข้าเป็นโปรเจกต์ FastAPI ที่สมบูรณ์และพร้อมใช้งาน คุณสามารถคัดลอกและวางไฟล์เหล่านี้ลงในโครงสร้างโฟลเดอร์ที่ถูกต้องได้เลย

### โครงสร้างโปรเจกต์

สร้างโฟลเดอร์หลักสำหรับโปรเจกต์ของคุณ (เช่น `choco_bb_scan_api`) แล้วสร้างไฟล์ต่างๆ ตามโครงสร้างนี้:

```
/choco_bb_scan_api/
├── .env                  # ไฟล์เก็บค่า Environment Variables
├── requirements.txt      # ไฟล์รวม Dependencies ของ Python
├── main.py               # ไฟล์หลักของ FastAPI (Endpoints)
├── crud.py               # ไฟล์ Logic สำหรับคุยกับ Database
├── database.py           # ไฟล์ตั้งค่าการเชื่อมต่อ Database
├── schemas.py            # ไฟล์ Pydantic Models สำหรับ validate ข้อมูล
└── security.py           # ไฟล์จัดการ JWT และ Password
```

---

### เนื้อหาของแต่ละไฟล์

คุณสามารถคัดลอกเนื้อหาทั้งหมดนี้ไปวางในไฟล์ที่ตรงกันได้เลย

#### 1. `.env`
*   **หน้าที่**: เก็บข้อมูลสำคัญ เช่น connection string และ secret key
*   **คำเตือน**: **ต้องแก้ไขค่าในไฟล์นี้ให้ตรงกับระบบของคุณ** และห้ามแชร์ไฟล์นี้ออกไป

```.env
# File: .env
# --- แก้ไขค่าเหล่านี้ให้ตรงกับระบบของคุณ ---

# 1. Database Connection String (ตัวอย่างสำหรับ SQL Server)
# หากใช้ Database อื่น (เช่น PostgreSQL) ให้เปลี่ยน connection string
# รูปแบบ: mssql+pyodbc://<user>:<password>@<server_name>/<database_name>?driver=ODBC+Driver+17+for+SQL+Server
DATABASE_URL="mssql+pyodbc://sa:YourStrongPassword@localhost/YourDatabase?driver=ODBC+Driver+17+for+SQL+Server"

# 2. JWT Settings
# **สำคัญมาก**: ควรสร้าง key นี้แบบสุ่มและเก็บเป็นความลับ (ห้ามใช้ค่านี้ใน Production)
# สามารถสร้างได้โดยใช้คำสั่ง: openssl rand -hex 32
JWT_SECRET_KEY="09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

#### 2. `requirements.txt`
*   **หน้าที่**: ระบุรายการ Python packages ที่ต้องติดตั้ง

```txt
# File: requirements.txt

# Core framework
fastapi
uvicorn[standard]

# Database
sqlalchemy
python-dotenv
pyodbc  # Driver สำหรับ SQL Server (ถ้าใช้ DB อื่น ให้เปลี่ยน เช่น psycopg2-binary สำหรับ PostgreSQL)

# Security
python-jose[cryptography]
passlib[bcrypt]
```

#### 3. `database.py`
*   **หน้าที่**: สร้าง engine และ session สำหรับเชื่อมต่อกับฐานข้อมูลผ่าน SQLAlchemy

```python
# File: database.py

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("No DATABASE_URL set in .env file")

# สร้าง Engine สำหรับเชื่อมต่อฐานข้อมูล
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
```

#### 4. `schemas.py`
*   **หน้าที่**: กำหนดโครงสร้างข้อมูล (schema) โดยใช้ Pydantic เพื่อตรวจสอบความถูกต้องของข้อมูลที่รับส่งใน API

```python
# File: schemas.py

from pydantic import BaseModel

# Model สำหรับข้อมูลการสแกนที่รับจาก Client
class ScanData(BaseModel):
    ibarcode: str
    itote: str
    idate: str
    izone: str

# Model สำหรับ Token ที่จะส่งกลับไปให้ Client ตอน Login
class Token(BaseModel):
    access_token: str
    token_type: str

# Model สำหรับข้อมูล User (ใช้ภายใน)
class User(BaseModel):
    username: str

# Model สำหรับข้อมูล User ที่มีรหัสผ่าน (ใช้ภายใน)
class UserInDB(User):
    password: str
```

#### 5. `security.py`
*   **หน้าที่**: จัดการเรื่องความปลอดภัยทั้งหมด: การเข้ารหัส/ตรวจสอบรหัสผ่าน และการสร้าง/ตรวจสอบ JWT (Access Token)

```python
# File: security.py

import os
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt
from passlib.context import CryptContext
from dotenv import load_dotenv

load_dotenv()

# --- Password Hashing ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, stored_password):
    # ในโปรเจคนี้ เราเปรียบเทียบ plain text ตาม Requirement
    # หากรหัสผ่านใน DB ถูก hash ให้ใช้: return pwd_context.verify(plain_password, stored_password)
    return plain_password == stored_password

def get_password_hash(password):
    # ฟังก์ชันเสริมสำหรับสร้าง hash (ถ้าต้องการ)
    return pwd_context.hash(password)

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
```

#### 6. `crud.py`
*   **หน้าที่**: ย่อมาจาก Create, Read, Update, Delete เป็นไฟล์ที่รวมฟังก์ชันสำหรับจัดการข้อมูลในฐานข้อมูลโดยตรง

```python
# File: crud.py

from sqlalchemy.orm import Session
from sqlalchemy import text
import schemas

def get_user(db: Session, username: str) -> schemas.UserInDB | None:
    """
    Query เพื่อดึงข้อมูล user จาก tblUser
    **สำคัญ**: ตรวจสอบชื่อตารางและคอลัมน์ `UserID`, `Password` ว่าถูกต้อง
    """
    query = text("SELECT UserID, Password FROM tblUser WHERE UserID = :username")
    result = db.execute(query, {"username": username}).first()
    if result:
        user_data = dict(result.items())
        # ตรวจสอบให้แน่ใจว่า key ที่ได้จาก DB ตรงกับชื่อคอลัมน์
        return schemas.UserInDB(username=user_data['UserID'], password=user_data['Password'])
    return None

def execute_iscan_procedure(db: Session, scan_data: schemas.ScanData, username: str):
    """
    เรียก Stored Procedure เพื่อบันทึกข้อมูลการสแกน
    **สำคัญ**: เปลี่ยน 'UpdateScanBOM' เป็นชื่อ Stored Procedure ของคุณจริงๆ
    """
    query = text("""
        EXEC UpdateScanBOM
        @iUser=:iUser, 
        @iTote=:iTote, 
        @iBarcode=:iBarcode, 
        @iDate=:iDate, 
        @iZone=:iZone
    """)
    
    params = {
        "iUser": username,
        "iTote": scan_data.itote,
        "iBarcode": scan_data.ibarcode,
        "iDate": scan_data.idate,
        "iZone": scan_data.izone
    }
    
    # ใช้ try...finally เพื่อให้แน่ใจว่า connection ถูก commit และ close
    try:
        result_proxy = db.execute(query, params)
        
        if result_proxy.returns_rows:
            results = result_proxy.fetchall()
            columns = result_proxy.keys()
            data = [dict(zip(columns, row)) for row in results]
            db.commit() # Commit transaction หลัง execute สำเร็จ
            return data
        else:
            # ถ้า SP ไม่คืนค่าอะไร (เช่น ทำแค่ INSERT/UPDATE)
            db.commit() # Commit transaction
            return {"status": "success", "message": "Scan data recorded successfully."}
    except Exception as e:
        db.rollback() # Rollback transaction หากเกิด error
        raise e
```

#### 7. `main.py`
*   **หน้าที่**: ไฟล์หลักของแอปพลิเคชันที่กำหนด API endpoints, รับ request, และส่ง response

```python
# File: main.py

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from jose import JWTError, jwt

import crud
import schemas
import security
from database import get_db

app = FastAPI(title="CHOCO BB Scan API", version="1.0.0")

# --- CORS Middleware ---
# อนุญาตให้ Frontend (เช่น http://localhost:3000) เรียกใช้ API นี้ได้
origins = [
    "http://localhost",
    "http://localhost:3000",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Security & Dependencies ---
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, security.SECRET_KEY, algorithms=[security.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = schemas.User(username=username)
    except JWTError:
        raise credentials_exception
    
    user = crud.get_user(db, username=token_data.username)
    if user is None:
        raise credentials_exception
    return user

# --- API Routes ---
@app.post("/token", response_model=schemas.Token, tags=["Authentication"])
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """
    ใช้ Username และ Password เพื่อขอ Access Token
    """
    user = crud.get_user(db, form_data.username)
    if not user or not security.verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = security.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/iscan", tags=["Scanning"])
async def perform_scan(
    scan_data: schemas.ScanData, 
    db: Session = Depends(get_db), 
    current_user: schemas.User = Depends(get_current_user)
):
    """
    ส่งข้อมูลการสแกนไปบันทึกที่ฐานข้อมูล (ต้องใช้ Token)
    """
    try:
        results = crud.execute_iscan_procedure(db, scan_data, current_user.username)
        return {"idata": results}
    except Exception as e:
        print(f"Error executing stored procedure: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred on the server: {str(e)}")

@app.get("/users/me", response_model=schemas.User, tags=["Users"])
async def read_users_me(current_user: schemas.User = Depends(get_current_user)):
    """
    ดึงข้อมูลผู้ใช้ที่กำลัง login อยู่ (สำหรับทดสอบ Token)
    """
    return current_user

@app.get("/", tags=["Root"])
def read_root():
    """
    Endpoint หลักสำหรับตรวจสอบว่า API ทำงานอยู่หรือไม่
    """
    return {"message": "CHOCO BB Scan API is running."}

```

---

### วิธีการรันโปรเจกต์ (สรุป)

1.  **สร้างโฟลเดอร์และไฟล์**: สร้างโฟลเดอร์ `choco_bb_scan_api` และสร้างไฟล์ทั้ง 7 ไฟล์ข้างต้นพร้อมคัดลอกเนื้อหาไปวาง
2.  **แก้ไข `.env`**: เปิดไฟล์ `.env` และแก้ไข `DATABASE_URL` และ `JWT_SECRET_KEY` ให้ถูกต้อง
3.  **เปิด Terminal/Command Prompt**: ไปที่ไดเรกทอรีของโปรเจกต์ (`choco_bb_scan_api`)
4.  **ติดตั้ง Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
5.  **รันเซิร์ฟเวอร์**:
    ```bash
    uvicorn main:app --reload
    ```
6.  **ทดสอบ**: เปิดเว็บเบราว์เซอร์ไปที่ **http://127.0.0.1:8000/docs** เพื่อดูหน้าเอกสาร API และทดลองใช้งานได้ทันที

ตอนนี้คุณมีโปรเจกต์ FastAPI ที่สมบูรณ์แบบ, เป็นระเบียบ, และพร้อมสำหรับการนำไปพัฒนาต่อหรือเชื่อมต่อกับ Frontend แล้วครับ