import sqlite3
from datetime import datetime

def get_connection():
    conn = sqlite3.connect("database/vouchers.db")
    return conn

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vouchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL,
            plan TEXT NOT NULL,
            is_used INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pending_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            full_name TEXT,
            plan TEXT NOT NULL,
            status TEXT DEFAULT 'pending'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            full_name TEXT,
            username TEXT,
            plan TEXT NOT NULL,
            voucher_code TEXT NOT NULL,
            purchased_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            reminder_3day_sent INTEGER DEFAULT 0,
            reminder_1day_sent INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()

def add_voucher(code, plan):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO vouchers (code, plan) VALUES (?, ?)",
        (code, plan)
    )
    conn.commit()
    conn.close()

def get_voucher(plan):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, code FROM vouchers WHERE plan=? AND is_used=0 LIMIT 1",
        (plan,)
    )
    row = cursor.fetchone()
    conn.close()
    return row

def mark_used(voucher_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE vouchers SET is_used=1 WHERE id=?",
        (voucher_id,)
    )
    conn.commit()
    conn.close()

def count_vouchers(plan):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM vouchers WHERE plan=? AND is_used=0",
        (plan,)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count

def save_pending_payment(user_id, username, full_name, plan):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM pending_payments WHERE user_id=?",
        (user_id,)
    )
    cursor.execute(
        "INSERT INTO pending_payments (user_id, username, full_name, plan) VALUES (?, ?, ?, ?)",
        (user_id, username, full_name, plan)
    )
    conn.commit()
    conn.close()

def get_pending_payment(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT plan FROM pending_payments WHERE user_id=? AND status='pending'",
        (user_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row

def delete_pending_payment(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM pending_payments WHERE user_id=?",
        (user_id,)
    )
    conn.commit()
    conn.close()

def get_all_pending_payments():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_id, full_name, username, plan FROM pending_payments WHERE status='pending'"
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def save_user_history(user_id, full_name, username, plan, voucher_code, purchased_at, expires_at):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO user_history 
        (user_id, full_name, username, plan, voucher_code, purchased_at, expires_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
    (user_id, full_name, username, plan, voucher_code, purchased_at, expires_at)
    )
    conn.commit()
    conn.close()

def get_all_user_history():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT user_id, full_name, username, plan, voucher_code, purchased_at, expires_at
        FROM user_history
        ORDER BY purchased_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_user_history(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT plan, voucher_code, purchased_at, expires_at
        FROM user_history
        WHERE user_id=?
        ORDER BY purchased_at DESC
    """,
    (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_expiring_vouchers():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, user_id, full_name, plan, voucher_code, expires_at,
               reminder_3day_sent, reminder_1day_sent
        FROM user_history
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows

def mark_reminder_sent(history_id, reminder_type):
    conn = get_connection()
    cursor = conn.cursor()
    if reminder_type == "3day":
        cursor.execute(
            "UPDATE user_history SET reminder_3day_sent=1 WHERE id=?",
            (history_id,)
        )
    elif reminder_type == "1day":
        cursor.execute(
            "UPDATE user_history SET reminder_1day_sent=1 WHERE id=?",
            (history_id,)
        )
    conn.commit()
    conn.close()