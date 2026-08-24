import cv2
import time
import threading
from config import CAM_ID

_global_frame = None
_lock = threading.Lock()

def camera_thread():
    global _global_frame
    cap = cv2.VideoCapture(CAM_ID)
    while True:
        ret, frame = cap.read()
        if not ret: 
            time.sleep(1)
            cap = cv2.VideoCapture(CAM_ID)
            continue
        frame = cv2.resize(frame, (640, 480))
        cv2.rectangle(frame, (50, 50), (590, 430), (0, 255, 0), 2)
        cv2.putText(frame, "KHUNG QUET BIEN SO", (60, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        with _lock: 
            _global_frame = frame.copy()
        time.sleep(0.03)

def get_current_frame():
    """Hàm an toàn để lấy khung hình hiện tại cho AI chụp"""
    with _lock:
        if _global_frame is not None:
            return _global_frame.copy()
        return None