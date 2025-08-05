แน่นอนครับ การรันสคริปต์ Python (ในที่นี้คือ FastAPI server) ให้ทำงานเป็น Windows Service เป็นวิธีที่ยอดเยี่ยมในการทำให้แอปพลิเคชันของคุณทำงานตลอดเวลา, เริ่มต้นอัตโนมัติเมื่อเปิดเครื่อง, และสามารถจัดการ (Start, Stop, Restart) ผ่านเครื่องมือมาตรฐานของ Windows ได้

เราจะใช้ไลบรารีที่ได้รับความนิยมและเชื่อถือได้ชื่อว่า **`pywin32`** ซึ่งเป็นเครื่องมือสำหรับทำงานกับ Windows API โดยตรงจาก Python

---

### ภาพรวมขั้นตอน

1.  **ติดตั้ง `pywin32`**: ติดตั้งไลบรารีที่จำเป็น
2.  **สร้างไฟล์ Service Wrapper**: สร้างไฟล์ Python ใหม่ (เช่น `service.py`) ที่จะทำหน้าที่เป็น "ตัวหุ้ม" (Wrapper) ให้กับแอปพลิเคชัน FastAPI ของเรา เพื่อให้เข้ากันได้กับ Windows Service Manager
3.  **ติดตั้งและจัดการ Service**: ใช้ Command Prompt (ในฐานะ Administrator) เพื่อติดตั้ง, เริ่ม, หยุด, และลบ Service

---

### ขั้นตอนที่ 1: ติดตั้ง `pywin32`

เปิด Command Prompt หรือ PowerShell แล้วรันคำสั่ง:

```bash
pip install pywin32
```
**ข้อควรระวัง:** บางครั้งการติดตั้งอาจมีปัญหา หากพบปัญหา ให้ลองติดตั้งจากไฟล์ `.whl` โดยตรงจาก [GitHub releases ของ pywin32](https://github.com/mhammond/pywin32/releases) โดยเลือกเวอร์ชันที่ตรงกับ Python และสถาปัตยกรรม (32-bit/64-bit) ของคุณ

---

### ขั้นตอนที่ 2: สร้างไฟล์ Service Wrapper (`service.py`)

สร้างไฟล์ใหม่ชื่อ `service.py` ในโฟลเดอร์เดียวกับ `main.py` ของคุณ แล้วคัดลอกโค้ดทั้งหมดนี้ไปวาง

**ไฟล์ `service.py`**
```python
# File: service.py
import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import uvicorn
import threading
import os
import sys

# --- เปลี่ยนการทำงานปัจจุบันไปที่ไดเรกทอรีของสคริปต์ ---
# สำคัญมากเพื่อให้แอปพลิเคชันหาไฟล์อื่นๆ เช่น .env หรือ main.py เจอ
os.chdir(os.path.dirname(sys.argv[0]))

# Import app จาก main.py
# เราต้องแน่ใจว่า path ถูกต้อง
from main import app 

class FastAPIAppService(win32serviceutil.ServiceFramework):
    # --- ตั้งค่า Service ---
    _svc_name_ = "CHOCO_BB_Scan_API_Service"
    _svc_display_name_ = "CHOCO BB Scan API Service"
    _svc_description_ = "Runs the FastAPI server for the CHOCO BB Scanning application."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)
        self.is_running = False
        self.server_thread = None

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self.is_running = False
        # ส่งสัญญาณให้ Event เพื่อปลุก Thread ที่กำลังรออยู่
        win32event.SetEvent(self.hWaitStop)
        # รอให้ Thread ของ Uvicorn หยุดทำงานอย่างสมบูรณ์
        if self.server_thread:
            self.server_thread.join()
        self.ReportServiceStatus(win32service.SERVICE_STOPPED)

    def SvcDoRun(self):
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )
        self.main()

    def main(self):
        self.is_running = True
        
        def run_server():
            """
            ฟังก์ชันนี้จะรัน Uvicorn server ใน Thread แยก
            """
            # เราไม่สามารถใช้ --reload ในโหมด service ได้
            # host='0.0.0.0' เพื่อให้เข้าถึงได้จากเครื่องอื่น
            # port=8000 คือ port ที่เราต้องการ
            config = uvicorn.Config(app, host="0.0.0.0", port=8000, log_level="info")
            server = uvicorn.Server(config)
            
            # เราต้องจัดการ loop การทำงานของ server เองเพื่อให้สามารถหยุดได้
            # สร้าง Thread สำหรับรัน server.run()
            server_run_thread = threading.Thread(target=server.run)
            server_run_thread.start()

            # รอจนกว่า is_running จะเป็น False (เมื่อ SvcStop ถูกเรียก)
            while self.is_running:
                # ให้ Thread หลักรอสัญญาณจาก SvcStop
                win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)

            # เมื่อได้รับสัญญาณหยุด ให้สั่งให้ server หยุดทำงาน
            server.should_exit = True
            server_run_thread.join() # รอให้ Thread ของ server หยุดสนิท

        # สร้างและเริ่ม Thread สำหรับรัน Uvicorn
        self.server_thread = threading.Thread(target=run_server)
        self.server_thread.start()

        servicemanager.LogInfoMsg(f"Service {self._svc_name_} is running.")
        
        # รอให้ Thread ของ server จบการทำงาน (ซึ่งจะไม่จบจนกว่า SvcStop จะถูกเรียก)
        self.server_thread.join()
        servicemanager.LogInfoMsg(f"Service {self._svc_name_} has stopped.")


if __name__ == '__main__':
    # ทำให้สามารถจัดการ service จาก command line ได้
    win32serviceutil.HandleCommandLine(FastAPIAppService)

```
**คำอธิบายโค้ดที่สำคัญ:**
*   `os.chdir(...)`: บรรทัดนี้สำคัญมาก! มันจะเปลี่ยน "working directory" ไปยังที่ที่ไฟล์ `service.py` อยู่ เพื่อให้แน่ใจว่าตอนที่ `import main` มันจะหาไฟล์ `.env` และไฟล์อื่นๆ เจอ
*   `FastAPIAppService`: เป็น Class ที่สืบทอดจาก `ServiceFramework` ของ `pywin32`
*   `_svc_name_`, `_svc_display_name_`, `_svc_description_`: เป็นการตั้งค่าชื่อและคำอธิบายที่จะแสดงใน Windows Services Manager
*   `SvcDoRun`: คือเมธอดหลักที่จะถูกเรียกเมื่อ Service เริ่มทำงาน
*   `SvcStop`: คือเมธอดที่จะถูกเรียกเมื่อเราสั่งหยุด Service
*   **Threading**: เราไม่สามารถรัน `uvicorn.run()` แบบ blocking ตรงๆ ได้ เพราะมันจะขวางการทำงานของ Service Manager ดังนั้น เราจึงต้องรัน Uvicorn ใน **Thread แยก** และใช้ `win32event` ในการสื่อสารระหว่าง Thread หลักของ Service กับ Thread ของ Uvicorn เพื่อสั่งให้มันหยุดทำงานอย่างนุ่มนวล

---

### ขั้นตอนที่ 3: ติดตั้งและจัดการ Service ผ่าน Command Line

คุณต้องเปิด **Command Prompt (cmd) หรือ PowerShell ในฐานะ Administrator** (คลิกขวา -> Run as administrator) แล้ว `cd` ไปยังไดเรกทอรีของโปรเจกต์คุณ

**1. ติดตั้ง Service:**
รันคำสั่งนี้เพื่อลงทะเบียน Service ของคุณกับ Windows
```bash
python service.py install
```
ถ้าสำเร็จ จะขึ้นว่า `Service ... installed`

**2. เริ่มการทำงานของ Service:**
คุณสามารถเริ่ม Service ได้ 2 วิธี:
*   **ผ่าน Command Line:**
    ```bash
    python service.py start
    ```
    หรือ
    ```bash
    net start CHOCO_BB_Scan_API_Service
    ```
*   **ผ่าน Windows Services Manager:**
    *   กด `Win + R` พิมพ์ `services.msc` แล้วกด Enter
    *   มองหา Service ที่ชื่อ `"CHOCO BB Scan API Service"`
    *   คลิกขวาแล้วเลือก `Start`

**3. ตรวจสอบการทำงาน:**
ลองเปิดเบราว์เซอร์แล้วเข้าไปที่ `http://localhost:8000/docs` หรือ `http://your-ip-address:8000/docs` ควรจะเห็นหน้า Swagger UI ของคุณ

**4. หยุดการทำงานของ Service:**
```bash
python service.py stop
```
หรือ
```bash
net stop CHOCO_BB_Scan_API_Service
```

**5. Restart Service:**
```bash
python service.py restart
```

**6. ลบ (ถอนการติดตั้ง) Service:**
**สำคัญ:** คุณต้องหยุด Service ก่อนที่จะลบมัน
```bash
python service.py stop
python service.py remove
```

**ข้อควรระวังและคำแนะนำเพิ่มเติม:**
*   **Debugging**: การดีบัก Service จะยากกว่าการรันปกติ เพราะมันทำงานใน Background หาก Service สตาร์ทไม่ขึ้น ให้ไปดูที่ **Event Viewer** ของ Windows (ในส่วนของ `Windows Logs` -> `Application`) เพื่อหาข้อความ Error ที่ `servicemanager` ได้บันทึกไว้
*   **การอัปเดตโค้ด**: ทุกครั้งที่คุณแก้ไขโค้ดใน `main.py`, `crud.py` หรือไฟล์อื่นๆ คุณต้อง **Restart Service** เพื่อให้มันโหลดโค้ดใหม่:
    ```bash
    python service.py restart
    ```
*   **Virtual Environment**: หากคุณใช้ Virtual Environment (เช่น venv) คุณต้องแน่ใจว่าตอนรันคำสั่งใน Command Prompt คุณได้ activate environment นั้นแล้ว หรือระบุ path ไปยัง python.exe ของ environment นั้นโดยตรง เช่น `C:\path\to\your\venv\Scripts\python.exe service.py install`