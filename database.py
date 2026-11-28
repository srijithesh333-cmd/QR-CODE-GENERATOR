import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "qrverse.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # QR records table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS qr_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            qr_type TEXT NOT NULL,
            raw_content TEXT NOT NULL,
            payload TEXT NOT NULL,
            fill_color TEXT DEFAULT '#000000',
            back_color TEXT DEFAULT '#ffffff',
            filename TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Default admin user matching college project report: admin / 1234
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("1234"))
        )
    
    conn.commit()
    conn.close()

def authenticate_user(username, password):
    if not username or not password:
        return False
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT username, password_hash FROM users WHERE username = ?", (username.strip(),))
    user = cursor.fetchone()
    conn.close()
    if user and check_password_hash(user["password_hash"], password):
        return True
    return False

def register_user(username, password):
    username = username.strip()
    if not username or not password or len(username) < 3 or len(password) < 4:
        return False, "Username must be at least 3 chars and password at least 4 chars"
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password))
        )
        conn.commit()
        conn.close()
        return True, "User registered successfully"
    except sqlite3.IntegrityError:
        conn.close()
        return False, "Username already exists"

def save_qr_record(username, qr_type, raw_content, payload, fill_color, back_color, filename):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO qr_records (username, qr_type, raw_content, payload, fill_color, back_color, filename)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (username, qr_type, raw_content.strip(), payload.strip(), fill_color, back_color, filename))
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id

def find_exact_qr(query, username=None):
    """
    Finds exact or high-confidence match for input text or URL.
    Returns the exact record if found, matching prompt requirement.
    """
    if not query or not query.strip():
        return None
    query_str = query.strip()
    conn = get_connection()
    cursor = conn.cursor()
    
    sql = """
        SELECT * FROM qr_records 
        WHERE (LOWER(raw_content) = LOWER(?) OR LOWER(payload) = LOWER(?))
    """
    params = [query_str, query_str]
    
    if username and username != "admin":
        sql += " AND username = ?"
        params.append(username)
        
    sql += " ORDER BY id DESC LIMIT 1"
    
    cursor.execute(sql, params)
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def search_qr_records(query=None, qr_type=None, username=None, limit=100):
    conn = get_connection()
    cursor = conn.cursor()
    sql = "SELECT * FROM qr_records WHERE 1=1"
    params = []
    
    if username and username != "admin":
        sql += " AND username = ?"
        params.append(username)
        
    if qr_type and qr_type.lower() != "all":
        sql += " AND qr_type = ?"
        params.append(qr_type.lower())
        
    if query and query.strip():
        q = f"%{query.strip()}%"
        sql += " AND (raw_content LIKE ? OR payload LIKE ? OR qr_type LIKE ?)"
        params.extend([q, q, q])
        
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_stats(username=None):
    conn = get_connection()
    cursor = conn.cursor()
    
    user_filter = ""
    params = []
    if username and username != "admin":
        user_filter = "WHERE username = ?"
        params = [username]
        
    cursor.execute(f"SELECT COUNT(*) as total FROM qr_records {user_filter}", params)
    total_count = cursor.fetchone()["total"]
    
    cursor.execute(f"SELECT qr_type, created_at FROM qr_records {user_filter} ORDER BY id DESC LIMIT 1", params)
    last_row = cursor.fetchone()
    last_qr_type = last_row["qr_type"] if last_row else "None"
    last_created_at = last_row["created_at"] if last_row else "N/A"
    
    cursor.execute(f"SELECT qr_type, COUNT(*) as count FROM qr_records {user_filter} GROUP BY qr_type", params)
    type_counts_rows = cursor.fetchall()
    type_counts = {r["qr_type"]: r["count"] for r in type_counts_rows}
    
    cursor.execute(f"SELECT * FROM qr_records {user_filter} ORDER BY id DESC LIMIT 5", params)
    recent = [dict(r) for r in cursor.fetchall()]
    
    conn.close()
    return {
        "total_count": total_count,
        "last_qr_type": last_qr_type,
        "last_created_at": last_created_at,
        "type_counts": type_counts,
        "recent_records": recent
    }

def delete_qr_record(record_id, username=None):
    conn = get_connection()
    cursor = conn.cursor()
    
    # Retrieve filename to safely delete from disk if exists
    cursor.execute("SELECT filename FROM qr_records WHERE id = ?", (record_id,))
    row = cursor.fetchone()
    filename = row["filename"] if row else None
    
    if username and username != "admin":
        cursor.execute("DELETE FROM qr_records WHERE id = ? AND username = ?", (record_id, username))
    else:
        cursor.execute("DELETE FROM qr_records WHERE id = ?", (record_id,))
        
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    if deleted and filename:
        full_path = os.path.join(os.path.dirname(__file__), "static", "qrcodes", filename)
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except Exception:
                pass
    return deleted

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
