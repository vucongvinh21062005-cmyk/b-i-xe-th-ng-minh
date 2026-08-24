import cv2
import easyocr
from difflib import SequenceMatcher
from config import DO_CHINH_XAC_CHAP_NHAN

print("ĐANG TẢI AI NÂNG CẤP...")
try:
    reader = easyocr.Reader(['en'], gpu=False) 
    print("AI ĐÃ SẴN SÀNG!")
except Exception as e:
    print(f"Lỗi tải AI: {e}")
    reader = None

def ai_read_plate(image):
    if reader is None or image is None: 
        return "KHONG-DOC-DUOC"
    try:
        roi = image[50:430, 50:590]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        results = reader.readtext(gray)
        final_text = ""
        for (bbox, text, prob) in results:
            if prob > 0.3: 
                final_text += text
        
        clean_text = final_text.upper().replace("-", "").replace(".", "").replace(" ", "")
        
        if len(clean_text) > 6: 
            return clean_text
        return "KHONG-RO"
    except: 
        return "LOI-AI"

def kiem_tra_trung_khop(bien_vao, bien_ra):
    if bien_vao == bien_ra: 
        return True, 1.0
    
    if bien_vao in ["UNKNOWN", "KHONG-RO", "LOI-AI", "KHONG-DOC-DUOC"]:
        return True, 1.0
    ty_le_giong = SequenceMatcher(None, bien_vao, bien_ra).ratio()
    
    if ty_le_giong >= DO_CHINH_XAC_CHAP_NHAN:
        return True, ty_le_giong
    else:
        return False, ty_le_giong