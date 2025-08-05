# File: crud.py (ฉบับปรับปรุง)

from sqlalchemy.orm import Session
from sqlalchemy import text
import schemas  # <-- แก้ไขแล้ว
import security # <-- แก้ไขแล้ว

def get_user(db: Session, username: str):
    # Query เพื่อดึงข้อมูล user จาก tblUser
    # **สำคัญ**: เปลี่ยน "Password" เป็นชื่อคอลัมน์รหัสผ่านของคุณ
    query = text("SELECT UserID, Password FROM tblUser WHERE UserID = :username")
    result = db.execute(query, {"username": username}).first()
    if result:
        # result จะเป็น tuple (UserID, Password)
        return {"username": result[0], "password": result[1]}
    return None

def execute_iscan_procedure(db: Session, scan_data: schemas.ScanData, username: str):
    # **สำคัญ**: เปลี่ยน 'YourStoredProcedureName' เป็นชื่อ SP ของคุณ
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

    result = db.execute(query, params).fetchall()
    
    # แปลงผลลัพธ์จาก list of tuples ให้อยู่ในรูปแบบ list of dictionaries
    # เพื่อให้ง่ายต่อการแปลงเป็น JSON
    columns = result[0].keys() if result else []
    data = [dict(zip(columns, row)) for row in result]
    
    return data