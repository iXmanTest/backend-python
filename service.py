# File: service.py

# =================== IMPORTS ===================
import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import uvicorn
import threading
import os
import sys
from dotenv import load_dotenv
import traceback  # <-- สำคัญมากสำหรับการดีบัก
from datetime import datetime # <-- สำหรับบันทึกเวลา

# =================== PATH & LOGGING SETUP ===================
_PROJECT_DIR = os.path.dirname(os.path.realpath(__file__))
LOG_FILE = os.path.join(_PROJECT_DIR, "service_debug.log")

# ฟังก์ชันสำหรับเขียน Log
def write_log(message):
    """เขียนข้อความพร้อมเวลาลงในไฟล์ Log"""
    try:
        with open(LOG_FILE, 'a') as f:
            f.write(f"[{datetime.now()}] {message}\n")
    except:
        # กรณีที่เขียนไฟล์ไม่ได้จริงๆ (ซึ่งไม่ควรเกิด)
        pass

# Redirect stdout and stderr to our log file
# นี่คือส่วนที่สำคัญที่สุดในการดักจับ Error ทั้งหมด
try:
    sys.stdout = open(LOG_FILE, 'w', 1) # 'w' = เขียนทับทุกครั้งที่เริ่ม, 1 = line buffering
    sys.stderr = open(LOG_FILE, 'w', 1)
except Exception as e:
    # ถ้าแม้แต่การเปิดไฟล์ log ยังทำไม่ได้ ให้บันทึกผ่าน servicemanager
    servicemanager.LogErrorMsg(f"FATAL: Could not open log file at {LOG_FILE}. Error: {e}")
    sys.exit(1)

# เริ่มบันทึกการทำงาน
write_log("="*50)
write_log("SERVICE SCRIPT INITIALIZING...")
write_log(f"Project Directory: {_PROJECT_DIR}")

try:
    os.chdir(_PROJECT_DIR)
    write_log(f"Working directory changed to: {os.getcwd()}")
    
    if _PROJECT_DIR not in sys.path:
        sys.path.append(_PROJECT_DIR)
        write_log(f"Appended to sys.path: {_PROJECT_DIR}")

    dotenv_path = os.path.join(_PROJECT_DIR, '.env')
    write_log(f"Attempting to load .env from: {dotenv_path}")
    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path=dotenv_path)
        write_log(".env file loaded successfully.")
    else:
        write_log("WARNING: .env file not found.")

    # --- Import app ---
    write_log("Attempting to import 'app' from 'main'")
    from main import app
    write_log("'app' imported successfully.")

except Exception:
    write_log(f"CRITICAL SETUP/IMPORT ERROR:\n{traceback.format_exc()}")
    sys.exit(1)


# =================== SERVICE CLASS DEFINITION ===================
class FastAPIAppService(win32serviceutil.ServiceFramework):
    _svc_name_ = "CHOCO_BB_Scan_API_Service"
    _svc_display_name_ = "CHOCO BB Scan API Service"
    _svc_description_ = "Runs the FastAPI server for the CHOCO BB Scanning application."

    def __init__(self, args):
        write_log("Service __init__ called.")
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.is_running = False
        self.server_thread = None

    def SvcStop(self):
        write_log("SvcStop called.")
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self.is_running = False
        win32event.SetEvent(self.hWaitStop)
        if self.server_thread:
            self.server_thread.join()
        self.ReportServiceStatus(win32service.SERVICE_STOPPED)

    def SvcDoRun(self):
        write_log("SvcDoRun called. Starting main logic.")
        self.main()
        write_log("SvcDoRun finished.")


    def main(self):
        self.is_running = True
        
        try:
            server_port = int(os.getenv("APP_PORT", 8000))
            write_log(f"Server port configured to: {server_port}")
        except Exception:
            write_log(f"ERROR reading port:\n{traceback.format_exc()}")
            server_port = 8000
            write_log(f"Defaulting to port: {server_port}")
        
        def run_server_in_thread():
            try:
                write_log("Uvicorn thread starting...")
                # ลองรันแบบที่ง่ายที่สุดก่อน เพื่อลดปัจจัยเสี่ยง
                uvicorn.run(
                    "main:app", # ใช้ string แทน object เพื่อให้ uvicorn จัดการ reload (ถ้าจำเป็น)
                    host="0.0.0.0", 
                    port=server_port,
                    log_level="info"
                )
                write_log("Uvicorn thread finished.")
            except Exception:
                # นี่คือจุดที่น่าจะจับ Error ได้
                write_log(f"FATAL ERROR inside uvicorn thread:\n{traceback.format_exc()}")
                self.SvcStop()

        self.server_thread = threading.Thread(target=run_server_in_thread)
        self.server_thread.start()
        write_log(f"Service '{self._svc_name_}' main logic is running, waiting for stop signal...")
        
        # รอให้ Service ถูกสั่งหยุด
        win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)


# =================== COMMAND LINE HANDLER ===================
if __name__ == '__main__':
    try:
        write_log(f"Command line handler called with args: {sys.argv}")
        win32serviceutil.HandleCommandLine(FastAPIAppService)
    except Exception:
        write_log(f"ERROR in command line handler:\n{traceback.format_exc()}")