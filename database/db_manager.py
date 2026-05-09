"""
database/db_manager.py
======================
SQLite veritabanı kurulum ve yönetim modülü.
Sipariş, stok ve müşteri tablolarını oluşturur.
Ayrıca demo için örnek veri ekler.
"""

import sqlite3
import os
from datetime import datetime, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(__file__), "omniagent.db")


def get_connection():
    """Veritabanı bağlantısı döner. Her fonksiyon bunu kullanır."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Sonuçları dict gibi erişilebilir yapar
    return conn


def initialize_database():
    """
    Tüm tabloları oluşturur.
    Eğer tablolar zaten varsa dokunmaz (IF NOT EXISTS).
    """
    conn = get_connection()
    cursor = conn.cursor()

    # ── Siparişler Tablosu ──────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            customer_phone TEXT,
            product     TEXT NOT NULL,
            quantity    INTEGER NOT NULL,
            status      TEXT DEFAULT 'hazırlanıyor',
            -- Olası statuslar: hazırlanıyor | kargoda | teslim edildi | iptal
            created_at  TEXT DEFAULT (datetime('now', 'localtime')),
            updated_at  TEXT DEFAULT (datetime('now', 'localtime')),
            notes       TEXT
        )
    """)

    # ── Stok Tablosu ────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock (
            product_id   TEXT PRIMARY KEY,
            product_name TEXT NOT NULL,
            category     TEXT,
            quantity     INTEGER NOT NULL DEFAULT 0,
            unit         TEXT DEFAULT 'adet',
            threshold    INTEGER DEFAULT 10,  -- kritik eşik (bu altına düşünce bildirim gider)
            price        REAL DEFAULT 0.0,
            updated_at   TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # ── Müşteriler Tablosu ───────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            phone        TEXT UNIQUE,
            email        TEXT,
            total_orders INTEGER DEFAULT 0,
            created_at   TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # ── Sistem Logları ───────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_logs (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_name TEXT,
            action     TEXT,
            detail     TEXT,
            timestamp  TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Veritabanı tabloları oluşturuldu.")


def seed_demo_data():
    """
    Demo için örnek veri ekler.
    Zaten veri varsa tekrar ekleme yapmaz.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Stok verisi zaten varsa atla
    existing = cursor.execute("SELECT COUNT(*) FROM stock").fetchone()[0]
    if existing > 0:
        print("ℹ️  Demo verisi zaten mevcut, atlandı.")
        conn.close()
        return

    # ── Stok Ekle ───────────────────────────────────────────────────
    stock_data = [
        ("PRD001", "İran Safranı",       "Baharat",   150, "gram",  20, 45.0),
        ("PRD002", "Domates",            "Sebze",     500, "kg",    50, 8.5),
        ("PRD003", "Zeytinyağı (500ml)", "Sıvı Yağ",  80, "adet",  15, 120.0),
        ("PRD004", "Organik Bal (1kg)",  "Arıcılık",   8, "adet",  10, 250.0),  # ← kritik stok
        ("PRD005", "Kırmızı Biber",      "Baharat",   200, "gram",  30, 15.0),
        ("PRD006", "Antep Fıstığı",      "Kuruyemiş",  5, "kg",    10, 180.0),  # ← kritik stok
    ]
    cursor.executemany("""
        INSERT INTO stock (product_id, product_name, category, quantity, unit, threshold, price)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, stock_data)

    # ── Müşteri Ekle ─────────────────────────────────────────────────
    customers = [
        ("Ahmet Yılmaz",  "+905551234567", "ahmet@mail.com"),
        ("Fatma Kaya",    "+905559876543", "fatma@mail.com"),
        ("Mehmet Demir",  "+905553334444", None),
    ]
    cursor.executemany("""
        INSERT INTO customers (name, phone, email) VALUES (?, ?, ?)
    """, customers)

    # ── Sipariş Ekle ─────────────────────────────────────────────────
    orders = [
        (128, "Ahmet Yılmaz", "+905551234567", "İran Safranı",       2, "kargoda",        "Kargo firması: Aras"),
        (129, "Fatma Kaya",   "+905559876543", "Zeytinyağı (500ml)", 3, "hazırlanıyor",   None),
        (130, "Mehmet Demir", "+905553334444", "Organik Bal (1kg)",  1, "teslim edildi",  None),
        (131, "Ahmet Yılmaz", "+905551234567", "Domates",           10, "hazırlanıyor",   "Sabah kargo"),
    ]
    # id'yi manuel vermek için INSERT OR IGNORE kullan
    for o in orders:
        cursor.execute("""
            INSERT OR IGNORE INTO orders (id, customer_name, customer_phone, product, quantity, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, o)

    conn.commit()
    conn.close()
    print("✅ Demo verisi eklendi.")


# ── Sipariş Fonksiyonları ────────────────────────────────────────────────────

def get_order_status(order_id: int) -> dict:
    """Sipariş ID'sine göre durum bilgisi döner."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM orders WHERE id = ?", (order_id,)
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return {"error": f"{order_id} numaralı sipariş bulunamadı."}


def get_all_orders(status_filter: str = None) -> list:
    """Tüm siparişleri listeler, opsiyonel status filtresi ile."""
    conn = get_connection()
    if status_filter:
        rows = conn.execute(
            "SELECT * FROM orders WHERE status = ? ORDER BY id DESC", (status_filter,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_order_status(order_id: int, new_status: str) -> dict:
    """Sipariş durumunu günceller."""
    conn = get_connection()
    conn.execute(
        "UPDATE orders SET status = ?, updated_at = datetime('now','localtime') WHERE id = ?",
        (new_status, order_id)
    )
    conn.commit()
    conn.close()
    return {"success": True, "order_id": order_id, "new_status": new_status}


# ── Stok Fonksiyonları ───────────────────────────────────────────────────────

def get_stock_level(product_name: str) -> dict:
    """Ürün adına göre stok bilgisi döner (kısmi eşleşme destekler)."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM stock WHERE product_name LIKE ?", (f"%{product_name}%",)
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return {"error": f"'{product_name}' ürünü stokta bulunamadı."}


def get_all_stock() -> list:
    """Tüm stok listesini döner."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM stock ORDER BY category, product_name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_critical_stock() -> list:
    """Kritik eşiğin altındaki ürünleri döner."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM stock WHERE quantity <= threshold ORDER BY quantity ASC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_stock(product_id: str, change: int, operation: str = "add") -> dict:
    """
    Stok günceller.
    operation='add'      → mevcut stoka ekler
    operation='subtract' → mevcut stoktan çıkarır
    operation='set'      → direkt olarak ayarlar
    """
    conn = get_connection()
    if operation == "add":
        conn.execute(
            "UPDATE stock SET quantity = quantity + ?, updated_at = datetime('now','localtime') WHERE product_id = ?",
            (change, product_id)
        )
    elif operation == "subtract":
        conn.execute(
            "UPDATE stock SET quantity = MAX(0, quantity - ?), updated_at = datetime('now','localtime') WHERE product_id = ?",
            (change, product_id)
        )
    elif operation == "set":
        conn.execute(
            "UPDATE stock SET quantity = ?, updated_at = datetime('now','localtime') WHERE product_id = ?",
            (change, product_id)
        )
    conn.commit()
    conn.close()
    return {"success": True, "product_id": product_id, "operation": operation, "change": change}


# ── Log Fonksiyonu ────────────────────────────────────────────────────────────

def log_action(agent_name: str, action: str, detail: str = ""):
    """Ajan eylemlerini veritabanına loglar."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO agent_logs (agent_name, action, detail) VALUES (?, ?, ?)",
        (agent_name, action, detail)
    )
    conn.commit()
    conn.close()


def get_logs(limit: int = 50) -> list:
    """Son N logu döner."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM agent_logs ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Script olarak çalıştırılırsa ──────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 Veritabanı başlatılıyor...")
    initialize_database()
    seed_demo_data()
    print("\n📊 Mevcut stok:")
    for item in get_all_stock():
        status = "⚠️ KRİTİK" if item["quantity"] <= item["threshold"] else "✅"
        print(f"  {status} {item['product_name']}: {item['quantity']} {item['unit']}")
    print("\n📦 Siparişler:")
    for order in get_all_orders():
        print(f"  #{order['id']} - {order['customer_name']} | {order['product']} | {order['status']}")