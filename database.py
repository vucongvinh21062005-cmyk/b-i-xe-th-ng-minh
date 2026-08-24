import sqlite3
from config import DB_NAME
def init_db():
    """Khởi tạo cơ sở dữ liệu và các bảng cần thiết"""
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS parking_sessions 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  card_uid TEXT, plate_num TEXT, 
                  time_in TEXT, time_out TEXT, 
                  price INTEGER DEFAULT 0, status TEXT, 
                  img_in TEXT, img_out TEXT)''')
                  
    # Thêm Index giúp tìm kiếm cực nhanh khi bãi xe có hàng ngàn lượt
    c.execute('CREATE INDEX IF NOT EXISTS idx_status ON parking_sessions(status)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_card_uid ON parking_sessions(card_uid)')
    conn.commit()
    conn.close()
def get_db_connection():
    return sqlite3.connect(DB_NAME)