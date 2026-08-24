import os

# --- CẤU HÌNH HỆ THỐNG ---
CAM_ID = 0  
GIA_MOT_GIO = 5000 
MIEN_PHI_DUOI_PHUT = 1
DO_CHINH_XAC_CHAP_NHAN = 0.7 

# --- CẤU HÌNH THƯ MỤC ---
DB_NAME = 'parking.db'
IMAGE_DIR = 'static/images'

# Tự động dọn dẹp và chuẩn bị thư mục
if not os.path.exists(IMAGE_DIR):
    os.makedirs(IMAGE_DIR)