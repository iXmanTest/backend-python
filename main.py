# File: main.py

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from jose import JWTError, jwt

import crud
import schemas  # <-- ตรวจสอบว่า import ถูกต้อง
import security
from database import get_db

app = FastAPI(title="CHOCO BB Scan API", version="1.0.0")

# --- CORS Middleware (ปรับปรุงให้รองรับ IP ในวง LAN) ---

# ใช้ allow_origin_regex เพื่อจับคู่กับ IP Address ใน Network ของคุณ
# r"http://192\.168\.115\.\d{1,3}:3000" หมายถึง:
# - http://
# - 192.168.115. (จุดต้อง escape ด้วย \)
# - \d{1,3} : ตัวเลข 1 ถึง 3 ตัว (0-999)
# - :3000 : Port 3000
allow_origin_regex = r"http://192\.168\.115\.\d{1,3}:3000"

# กำหนด origins ที่เป็น static ไว้ใน list
static_origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    # ระบุ origins ที่เป็น static
    allow_origins=static_origins, 
    # ระบุ origins ที่เป็น dynamic ผ่าน regex
    allow_origin_regex=allow_origin_regex, 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Security & Dependencies (เหมือนเดิม) ---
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
    user = crud.get_user(db, form_data.username)
    if not user or not security.verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = security.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

# --- จุดที่เปลี่ยนแปลง ---
@app.post("/api/iscan", response_model=schemas.ScanResponse, tags=["Scanning"])
async def perform_scan(
    scan_data: schemas.ScanData, 
    db: Session = Depends(get_db), 
    current_user: schemas.User = Depends(get_current_user)
):
    """
    Performs a scan and returns a list of results.
    The result `idata` will always be an array.
    """
    try:
        # crud.execute_iscan_procedure ตอนนี้จะคืนค่าเป็น list เสมอ
        results = crud.execute_iscan_procedure(db, scan_data, current_user.username)
        # ดังนั้น เราสามารถคืนค่าได้เลยโดยไม่ต้องกังวล
        return {"idata": results}
    except Exception as e:
        print(f"Error executing stored procedure: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred on the server: {str(e)}")

# (Endpoints ที่เหลือเหมือนเดิม)
@app.get("/users/me", response_model=schemas.User, tags=["Users"])
async def read_users_me(current_user: schemas.User = Depends(get_current_user)):
    return current_user

@app.get("/", tags=["Root"])
def read_root():
    return {"message": "CHOCO BB Scan API is running."}