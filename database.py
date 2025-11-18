# database.py
import sqlite3
import time

DB_NAME = "hosting_bot.db"

def create_tables():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                 user_id INTEGER PRIMARY KEY,
                 credits INTEGER DEFAULT 0,
                 referrer_id INTEGER,
                 joined_date TEXT
                 )''')
    # Running Bots Table
    c.execute('''CREATE TABLE IF NOT EXISTS bots (
                 bot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                 user_id INTEGER,
                 file_name TEXT,
                 pid INTEGER,
                 start_time TEXT,
                 vps_name TEXT DEFAULT 'Main Node'
                 )''')
    # VPS Table (Admin Panel)
    c.execute('''CREATE TABLE IF NOT EXISTS vps (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT,
                 ip TEXT,
                 status TEXT DEFAULT 'Active'
                 )''')
    conn.commit()
    conn.close()

def add_user(user_id, referrer_id=None, bonus=0):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if c.fetchone() is None:
        c.execute("INSERT INTO users (user_id, credits, referrer_id, joined_date) VALUES (?, ?, ?, ?)", 
                  (user_id, bonus, referrer_id, time.ctime()))
        conn.commit()
        return True # New user
    conn.close()
    return False # Existing user

def get_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    res = c.fetchone()
    conn.close()
    return res

def add_credits(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET credits = credits + ? WHERE user_id=?", (amount, user_id))
    conn.commit()
    conn.close()

def deduct_credits(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET credits = credits - ? WHERE user_id=?", (amount, user_id))
    conn.commit()
    conn.close()

def log_bot(user_id, file_name, pid):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO bots (user_id, file_name, pid, start_time) VALUES (?, ?, ?, ?)",
              (user_id, file_name, pid, time.ctime()))
    conn.commit()
    conn.close()

def remove_bot(pid):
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

def get_stats():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    users = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM bots")
    active = c.fetchone()[0]
    conn.close()
    return users, active

# Create tables on load
create_tables()