import cv2
import urllib.request
import numpy as np

# Lưu ý: Dùng link /shot.jpg thay vì /video
url = 'http://192.168.0.110:8080/shot.jpg'

print("Đang thử kết nối tới:", url)

while True:
    try:
        # 1. Tải hình ảnh về từ camera (giống như tải ảnh trên web)
        imgResp = urllib.request.urlopen(url)
        
        # 2. Chuyển dữ liệu thành mảng số
        imgNp = np.array(bytearray(imgResp.read()), dtype=np.uint8)
        
        # 3. Giải mã thành hình ảnh OpenCV
        img = cv2.imdecode(imgNp, -1)

        # 4. Hiển thị
        cv2.imshow('Test Camera', img)
        
        # Nhấn q để thoát
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    except Exception as e:
        print("Lỗi rồi: ", e)
        break

cv2.destroyAllWindows()