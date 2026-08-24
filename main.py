import math
import datetime
import time
import cv2
import sqlite3
import threading
from flask import Flask, render_template, Response, jsonify, request
# Import từ các file của chính chúng ta
from config import GIA_MOT_GIO, MIEN_PHI_DUOI_PHUT
from database import init_db, get_db_connection
from ai_core import ai_read_plate, kiem_tra_trung_khop
import camera_stream
app = Flask(__name__)

# Khởi tạo Database
init_db()
# ==========================================
# BIẾN TOÀN CỤC MỚI CỦA HỆ THỐNG
# ==========================================
system_mode = "AUTO"
last_scan_result = None

# ==========================================
# CÁC API GIAO TIẾP VỚI ESP32 VÀ WEB
# ==========================================

# API MỚI: Cung cấp thông tin lần scan thẻ thực tế cuối cùng
@app.route('/api/latest_scan')
def get_latest_scan():
    global last_scan_result
    return jsonify(last_scan_result) if last_scan_result else jsonify(None)

@app.route('/api/set_mode', methods=['POST'])
def set_mode():
    global system_mode
    data = request.get_json()
    mode = data.get('mode')
    if mode in ['AUTO', 'MANUAL']:
        system_mode = mode
        print(f"\n ĐÃ CHUYỂN CHẾ ĐỘ: {system_mode}")
        return jsonify({"status": "success", "mode": system_mode})
    return jsonify({"status": "error"}), 400

@app.route('/api/manual_open', methods=['POST'])
def manual_open():
    data = request.get_json()
    action = data.get('action')
    uid = data.get('uid')
    
    chieu = "VÀO" if action == 'IN' else "RA"
    print(f"\nLỆNH TỪ WEB: MỞ CỔNG {chieu} THỦ CÔNG CHO THẺ [{uid}]")
    
    # NẾU BẤM CHO XE RA -> ÉP DATABASE CHỐT SỔ ĐỂ GIẢI PHÓNG THẺ
    if action == 'OUT' and uid and uid != "---":
        conn = sqlite3.connect('parking.db')
        c = conn.cursor()
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Tìm cái xe đang kẹt ở trạng thái IN và ép nó thành OUT
        c.execute("UPDATE parking_sessions SET time_out=?, status='OUT' WHERE card_uid=? AND status='IN'", (now_str, uid))
        conn.commit()
        conn.close()
        print(" Đã giải phóng thẻ thành công! Thẻ có thể dùng lại.")
        
    return jsonify({"status": "success", "message": f"Đã mở cổng {chieu} và chốt sổ thẻ!"})

@app.route('/api/card_scan', methods=['POST'])
def card_scan():
    global last_scan_result
    try:
        data = request.get_json()
        uid = data.get('uid') if data else request.form.get('uid')
        if not uid: return "No UID", 400
        print(f"\n🔹 QUẸT THẺ: {uid}")

        # Lấy ảnh an toàn từ file camera_stream
        frame_chup = camera_stream.get_current_frame()
        
        ten_anh = "static/images/no_image.jpg"
        bien_so_hien_tai = "Unknown"

        if frame_chup is not None:
            timestamp = datetime.datetime.now().strftime("%H%M%S")
            ten_anh = f"static/images/{uid}_{timestamp}.jpg"
            cv2.imwrite(ten_anh, frame_chup)
            print(" AI đang đọc biển số...")
            bien_so_hien_tai = ai_read_plate(frame_chup)
            print(f"Biển số đọc được: {bien_so_hien_tai}")

        conn = get_db_connection()
        c = conn.cursor()
        now = datetime.datetime.now()
        time_str = now.strftime("%Y-%m-%d %H:%M:%S")

        # Khởi tạo thông tin scan cơ bản để server "nhớ"
        scan_info = {
            'uid': uid,
            'plate': bien_so_hien_tai,
            'time': time_str,
            'status': 'SCAN_ERROR', # Mặc định là lỗi
            'error_message': None
        }

        c.execute("SELECT * FROM parking_sessions WHERE card_uid=? AND status='IN'", (uid,))
        xe_dang_gui = c.fetchone()

        if xe_dang_gui:
            # === XE RA ===
            bien_so_luc_vao = xe_dang_gui[2] 
            duoc_phep_ra, ty_le = kiem_tra_trung_khop(bien_so_luc_vao, bien_so_hien_tai)
            print(f"SO SÁNH: Vào [{bien_so_luc_vao}] vs Ra [{bien_so_hien_tai}] -> Giống: {int(ty_le*100)}%")
            
            # === NẾU SO SÁNH THẤT BẠI (AI chặn) ===
            if not duoc_phep_ra:
                print("CẢNH BÁO: SAI BIỂN SỐ QUÁ NHIỀU! CHẶN LẠI.")
                conn.close()
                # Cập nhật thông tin scan lỗi cho server "nhớ"
                scan_info['status'] = 'AI_REJECTED'
                scan_info['error_message'] = f"Sai biển số (Vào: {bien_so_luc_vao}, Đọc: {bien_so_hien_tai})"
                last_scan_result = scan_info
                return jsonify(scan_info), 403 # Trả về thông tin lỗi cho client

            # === SO SÁNH THÀNH CÔNG (Xe Ra) ===
            id_session = xe_dang_gui[0]
            time_vao = datetime.datetime.strptime(xe_dang_gui[3], "%Y-%m-%d %H:%M:%S")
            phut_do = (now - time_vao).total_seconds()/60
            tong_tien = 0 if phut_do <= MIEN_PHI_DUOI_PHUT else math.ceil(phut_do) * GIA_MOT_GIO
            c.execute("UPDATE parking_sessions SET time_out=?, price=?, status='OUT', img_out=? WHERE id=?", 
                      (time_str, tong_tien, ten_anh, id_session))
            print(f"CHO PHÉP RA! Phí: {tong_tien}đ")
            conn.commit()
            conn.close()
            
            # Cập nhật thông tin scan thành công (Xe Ra) cho server "nhớ"
            scan_info['status'] = 'SUCCESS_OUT'
            scan_info['price'] = tong_tien
            scan_info['time_in'] = time_vao.strftime("%Y-%m-%d %H:%M:%S")
            last_scan_result = scan_info
            return "OK", 200
            
        else:
            # === XE VÀO (DB... INSERT...) ===
            c.execute("INSERT INTO parking_sessions (card_uid, plate_num, time_in, status, img_in) VALUES (?, ?, ?, 'IN', ?)", 
                      (uid, bien_so_hien_tai, time_str, ten_anh))
            print(f"GHI NHẬN VÀO: {bien_so_hien_tai}")
            conn.commit()
            conn.close()
            
            # Cập nhật thông tin scan thành công (Xe Vào) cho server "nhớ"
            scan_info['status'] = 'SUCCESS_IN'
            last_scan_result = scan_info
            return "OK", 200

    except Exception as e:
        print(f"LỖI: {e}")
        return str(e), 500

# API history chỉ lấy 5 bản ghi mới nhất từ lịch sử (dùng cho Dashbboard)
@app.route('/api/history')
def api_history():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM parking_sessions ORDER BY id DESC LIMIT 5")
    danh_sach = c.fetchall()
    conn.close()
    return jsonify(danh_sach)

# ==========================================
# CÁC ĐƯỜNG DẪN HIỂN THỊ GIAO DIỆN WEB
# ==========================================

@app.route('/')
def index(): 
    return render_template('index.html')

@app.route('/lich-su')
def lich_su():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM parking_sessions ORDER BY id DESC")
    danh_sach_xe = c.fetchall()
    conn.close()
    return render_template('history.html', data=danh_sach_xe)

@app.route('/video_vao')
def video_vao_feed():
    def gen():
        while True:
            frame_chup = camera_stream.get_current_frame()
            if frame_chup is None: 
                time.sleep(0.1)
                continue
            ret, buffer = cv2.imencode('.jpg', frame_chup)
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/video_ra')
def video_ra_feed(): 
    return video_vao_feed()

if __name__ == '__main__':
    # Bật luồng Camera
    t = threading.Thread(target=camera_stream.camera_thread)
    t.daemon = True
    t.start()
    
    print("CHẾ ĐỘ THÔNG MINH: CHẤP NHẬN SAI SỐ NHỎ KHI ĐỌC BIỂN SỐ!")
    # Chạy Server
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)