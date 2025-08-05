# File: crud.py

from sqlalchemy.orm import Session
from sqlalchemy import text
import schemas

def get_user(db: Session, username: str) -> schemas.UserInDB | None:
    """
    Query เพื่อดึงข้อมูล user จาก tblUser.
    คืนค่าเป็น UserInDB object หรือ None หากไม่พบ user.
    """
    query = text("SELECT UserID, Password FROM tblUser WHERE UserID = :username")
    
    # ใช้ .mappings() เพื่อแปลงผลลัพธ์เป็น object ที่ทำงานเหมือน dict
    result = db.execute(query, {"username": username}).mappings().first()

    if result:
        # แปลงค่า UserID ให้เป็น string เสมอเพื่อป้องกัน Pydantic validation error
        user_id_as_string = str(result['UserID'])
        
        return schemas.UserInDB(username=user_id_as_string, password=result['Password'])
    
    return None

def execute_iscan_procedure(db: Session, scan_data: schemas.ScanData, username: str) -> list:
    """
    เรียก Stored Procedure เพื่อบันทึกข้อมูลการสแกน.
    **ปรับปรุง**: ฟังก์ชันนี้จะคืนค่าเป็น List เสมอ.
    - หากมีข้อมูล: คืนค่าเป็น List of Dictionaries.
    - หากไม่มีข้อมูล: คืนค่าเป็น List ว่าง [].
    """
    # **สำคัญ**: ตรวจสอบว่าชื่อ Stored Procedure 'UpdateScanBOM' ถูกต้อง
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
    
    try:
        # ใช้ .mappings() เพื่อให้ผลลัพธ์เป็น iterator ของ dicts
        result_proxy = db.execute(query, params).mappings()
        
        # แปลง iterator ของ mappings เป็น list of dictionaries
        # ถ้าไม่มีผลลัพธ์ 'data' จะกลายเป็น list ว่าง [] โดยอัตโนมัติ
        data = list(result_proxy)
        
        # Commit transaction หลัง execute สำเร็จ
        db.commit()
        
        # คืนค่า list ที่ได้ ไม่ว่าจะมีข้อมูลหรือไม่
        return data

    except Exception as e:
        # หากเกิดข้อผิดพลาด ให้ยกเลิกการเปลี่ยนแปลงทั้งหมดใน transaction นี้
        db.rollback() 
        # ส่งต่อ error เพื่อให้ FastAPI จัดการ
        raise e