import sqlite3
import os

# Fayl aynan shu papkada yaratilishi uchun yo'lni to'g'rilaymiz
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, 'bot_database.sqlite')

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            invited_count INTEGER DEFAULT 0
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS groups (
            chat_id INTEGER PRIMARY KEY
        )
    ''')
    conn.commit()
    conn.close()

def get_invited_count(user_id: int) -> int:
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT invited_count FROM users WHERE user_id = ?', (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0

def add_invite(user_id: int, count: int = 1):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT invited_count FROM users WHERE user_id = ?', (user_id,))
    row = c.fetchone()
    if row:
        c.execute('UPDATE users SET invited_count = invited_count + ? WHERE user_id = ?', (count, user_id))
    else:
        c.execute('INSERT INTO users (user_id, invited_count) VALUES (?, ?)', (user_id, count))
    conn.commit()
    conn.close()

def add_group(chat_id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('INSERT OR IGNORE INTO groups (chat_id) VALUES (?)', (chat_id,))
    conn.commit()
    conn.close()

def get_all_groups():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT chat_id FROM groups')
    rows = c.fetchall()
    conn.close()
    return [row[0] for row in rows]

