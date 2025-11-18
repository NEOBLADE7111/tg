import sqlite3
import time
from datetime import datetime

DB_NAME = "hosting_data.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                 user_id INTEGER PRIMARY KEY,
                 credits INTEGER DEFAULT 0,
                 referrer_id INTEGER,
                 joined_date TEXT
                 )''')
    
    # Active Bots Table
    c.execute('''CREATE TABLE IF NOT EXISTS bots (
                 pid INTEGER PRIMARY KEY,
                 user_id INTEGER,
                 filename TEXT,
                 start_time TEXT,
                 vps_node TEXT
                 )''')
    
    # VPS Nodes Table (Admin Panel)
    c.execute('''CREATE TABLE IF NOT EXISTS vps (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT,
                 ip TEXT,
                 user TEXT,
                 password TEXT
                 )''')
    
    conn.commit()
    conn.close()

# --- User Functions ---
def add_user(user_id, referrer_id=None, bonus=0):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if c.fetchone() is None:
        join_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT INTO users (user_id, credits, referrer_id, joined_date) VALUES (?, ?, ?, ?)", 
                  (user_id, bonus, referrer_id, join_date))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def get_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    res = c.fetchone()
    conn.close()
    return res

def update_credits(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET credits = credits + ? WHERE user_id=?", (amount, user_id))
    conn.commit()
    conn.close()

# --- Bot Process Functions ---
def add_bot_process(pid, user_id, filename, vps="Main Node"):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO bots (pid, user_id, filename, start_time, vps_node) VALUES (?, ?, ?, ?, ?)",
              (pid, user_id, filename, start_time, vps))
    conn.commit()
    conn.close()

def remove_bot_process(pid):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM bots WHERE pid=?", (pid,))
    conn.commit()
    conn.close()

def get_user_bots(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM bots WHERE user_id=?", (user_id,))
    res = c.fetchall()
    conn.close()
    return res

def get_all_active_bots():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM bots")
    res = c.fetchone()[0]
    conn.close()
    return res

def get_all_users_count():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    res = c.fetchone()[0]
    conn.close()
    return res

# --- VPS Functions ---
def add_vps(name, ip, user, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO vps (name, ip, user, password) VALUES (?, ?, ?, ?)", (name, ip, user, password))
    conn.commit()
    conn.close()

def get_all_vps():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM vps")
    res = c.fetchall()
    conn.close()
    return res

init_db()