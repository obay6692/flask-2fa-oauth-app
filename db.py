# db.py
import sqlite3

DATABASE = 'users.db'

def init_db():
    with sqlite3.connect(DATABASE) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT UNIQUE,
            email TEXT UNIQUE,
            provider TEXT,
            password_hash TEXT,
            totp_secret TEXT,
            failed_attempts INTEGER DEFAULT 0,
            last_failed_attempt REAL
        )''')

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Returnerer resultater som ligner på dict-objekter
    return conn
