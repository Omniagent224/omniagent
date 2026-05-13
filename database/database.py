"""
AnadoluAI - Veritabanı Modülü
SQLite ile stok, sipariş, üye ve ajan log yönetimi
"""
import sqlite3
import os
import random
from datetime import datetime, timedelta
from streamlit_app.config import DB_PATH
from config import DB_PATH
def get_connection():
    """Veritabanı bağlantısı döner."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_database():
    """Veritabanı tablolarını oluşturur."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        city TEXT NOT NULL,
        phone TEXT,
        specialty TEXT,
        active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT,
        unit TEXT DEFAULT 'kg',
        base_price REAL NOT NULL,
        current_price REAL NOT NULL,
        description TEXT,
        member_id INTEGER,
        FOREIGN KEY (member_id) REFERENCES members(id)
    );
    
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        member_id INTEGER NOT NULL,
        quantity REAL NOT NULL DEFAULT 0,
        min_threshold REAL DEFAULT 10,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products(id),
        FOREIGN KEY (member_id) REFERENCES members(id)
    );
    
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT UNIQUE,
        city TEXT,
        sentiment_score REAL DEFAULT 0.5,
        total_orders INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        member_id INTEGER,
        status TEXT DEFAULT 'Yeni',
        total_amount REAL DEFAULT 0,
        shipping_city TEXT,
        weather_risk TEXT DEFAULT 'düşük',
        urgent_flag INTEGER DEFAULT 0,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (member_id) REFERENCES members(id)
    );
    
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity REAL NOT NULL,
        unit_price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    
    CREATE TABLE IF NOT EXISTS price_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        old_price REAL,
        new_price REAL,
        reason TEXT,
        changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        target_type TEXT DEFAULT 'admin',
        target_id INTEGER,
        message TEXT NOT NULL,
        notification_type TEXT DEFAULT 'info',
        is_read INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE IF NOT EXISTS agent_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_name TEXT NOT NULL,
        action TEXT NOT NULL,
        tool_used TEXT,
        input_data TEXT,
        output_data TEXT,
        sentiment TEXT,
        duration_ms INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE IF NOT EXISTS cooperative_matches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_member_id INTEGER,
        requester_member_id INTEGER,
        product_id INTEGER,
        quantity REAL,
        status TEXT DEFAULT 'Öneri',
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (supplier_member_id) REFERENCES members(id),
        FOREIGN KEY (requester_member_id) REFERENCES members(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    """)
    
    conn.commit()
    conn.close()

def seed_database():
    """Demo verisi ile veritabanını doldurur."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Mevcut veri varsa atla
    cursor.execute("SELECT COUNT(*) FROM members")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return
    
    # === ÜYELER ===
    members = [
        ("Ahmet Yılmaz", "Karabük", "05321234567", "Safran Üretimi"),
        ("Mehmet Demir", "Muğla", "05339876543", "Zeytin & Zeytinyağı"),
        ("Ayşe Kaya", "Antalya", "05441112233", "Sera Sebze"),
        ("Fatma Çelik", "Kastamonu", "05554443322", "Bal Üretimi"),
        ("Hasan Öztürk", "Konya", "05667778899", "Tahıl & Tohum"),
    ]
    cursor.executemany("INSERT INTO members (name, city, phone, specialty) VALUES (?, ?, ?, ?)", members)
    
    # === ÜRÜNLER ===
    products = [
        ("Safran (1kg)", "Baharat", "kg", 280000, 295000, "Karabük yöresine özgü premium safran", 1),
        ("Safran (100g)", "Baharat", "g", 32000, 33500, "Perakende paket safran", 1),
        ("Naturel Sızma Zeytinyağı (5L)", "Yağ", "L", 1650, 1750, "Soğuk sıkım zeytinyağı", 2),
        ("Sofralık Yeşil Zeytin (1kg)", "Zeytin", "kg", 280, 310, "El toplama sofralık zeytin", 2),
        ("Organik Domates (1kg)", "Sebze", "kg", 45, 52, "Sera organik domates", 3),
        ("Organik Biber (1kg)", "Sebze", "kg", 55, 62, "Sera organik biber", 3),
        ("Organik Salatalık (1kg)", "Sebze", "kg", 35, 40, "Sera organik salatalık", 3),
        ("Çam Balı (1kg)", "Bal", "kg", 850, 920, "Kastamonu çam balı", 4),
        ("Çiçek Balı (1kg)", "Bal", "kg", 650, 700, "Doğal çiçek balı", 4),
        ("Buğday Tohumu (50kg)", "Tohum", "çuval", 2800, 3100, "Sertifikalı buğday tohumu", 5),
        ("Arpa Tohumu (50kg)", "Tohum", "çuval", 2200, 2400, "Sertifikalı arpa tohumu", 5),
        ("NPK Gübre (25kg)", "Gübre", "çuval", 980, 1050, "15-15-15 NPK kompoze gübre", 5),
        ("Organik Gübre (25kg)", "Gübre", "çuval", 750, 820, "Organik solucan gübresi", 5),
    ]
    cursor.executemany(
        "INSERT INTO products (name, category, unit, base_price, current_price, description, member_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        products
    )
    
    # === STOK ===
    inventory_data = [
        # (product_id, member_id, quantity, min_threshold)
        (1, 1, 15, 5),    # Ahmet - Safran 1kg: 15 adet
        (2, 1, 85, 20),   # Ahmet - Safran 100g: 85 adet
        (3, 2, 120, 30),  # Mehmet - Zeytinyağı: 120 adet
        (4, 2, 200, 50),  # Mehmet - Zeytin: 200 kg
        (5, 3, 500, 100), # Ayşe - Domates: 500 kg
        (6, 3, 350, 80),  # Ayşe - Biber: 350 kg
        (7, 3, 280, 60),  # Ayşe - Salatalık: 280 kg
        (8, 4, 45, 10),   # Fatma - Çam Balı: 45 kg
        (9, 4, 60, 15),   # Fatma - Çiçek Balı: 60 kg
        (10, 5, 80, 20),  # Hasan - Buğday: 80 çuval
        (11, 5, 55, 15),  # Hasan - Arpa: 55 çuval
        (12, 5, 150, 30), # Hasan - NPK Gübre: 150 çuval (FAZLA)
        (13, 5, 8, 20),   # Hasan - Organik Gübre: 8 çuval (KRİTİK DÜŞÜK!)
        # Cross-member inventory (bazı üyelerin de gübreye ihtiyacı var)
        (12, 3, 5, 20),   # Ayşe - NPK Gübre: 5 çuval (KRİTİK DÜŞÜK!)
        (13, 3, 3, 15),   # Ayşe - Organik Gübre: 3 çuval (KRİTİK DÜŞÜK!)
    ]
    cursor.executemany(
        "INSERT INTO inventory (product_id, member_id, quantity, min_threshold) VALUES (?, ?, ?, ?)",
        inventory_data
    )
    
    # === MÜŞTERİLER ===
    customers = [
        ("Ali Vural", "05301112233", "İstanbul", 0.7, 5),
        ("Zeynep Arslan", "05312223344", "Ankara", 0.8, 3),
        ("Mustafa Şahin", "05323334455", "İzmir", 0.3, 8),
        ("Elif Yıldız", "05334445566", "Bursa", 0.9, 2),
        ("Burak Koç", "05345556677", "İstanbul", 0.5, 12),
        ("Selin Acar", "05356667788", "Antalya", 0.6, 4),
        ("Emre Güneş", "05367778899", "Ankara", 0.4, 6),
        ("Derya Aktaş", "05378889900", "Trabzon", 0.85, 1),
    ]
    cursor.executemany(
        "INSERT INTO customers (name, phone, city, sentiment_score, total_orders) VALUES (?, ?, ?, ?, ?)",
        customers
    )
    
    # === SİPARİŞLER (son 90 gün) ===
    statuses = ["Teslim Edildi", "Teslim Edildi", "Teslim Edildi", "Kargoda", "Hazırlanıyor", "Onay Bekliyor", "Yeni"]
    cities = ["İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Trabzon", "Konya"]
    
    now = datetime.now()
    orders_data = []
    order_items_data = []
    
    for i in range(60):
        days_ago = random.randint(0, 90)
        order_date = now - timedelta(days=days_ago)
        customer_id = random.randint(1, 8)
        member_id = random.randint(1, 5)
        status = random.choice(statuses) if days_ago > 3 else random.choice(["Yeni", "Onay Bekliyor", "Hazırlanıyor"])
        city = random.choice(cities)
        weather_risk = random.choice(["düşük", "düşük", "düşük", "orta", "yüksek"])
        urgent = 1 if (weather_risk == "yüksek" or random.random() < 0.1) else 0
        
        total = 0
        # 1-3 ürün per sipariş
        num_items = random.randint(1, 3)
        items_for_order = []
        for _ in range(num_items):
            prod_id = random.randint(1, 13)
            qty = random.randint(1, 10)
            # Fiyat lookup
            cursor.execute("SELECT current_price FROM products WHERE id=?", (prod_id,))
            price_row = cursor.fetchone()
            price = price_row[0] if price_row else 100
            total += qty * price
            items_for_order.append((prod_id, qty, price))
        
        orders_data.append((
            customer_id, member_id, status, total, city,
            weather_risk, urgent, None,
            order_date.strftime("%Y-%m-%d %H:%M:%S"),
            order_date.strftime("%Y-%m-%d %H:%M:%S")
        ))
    
    cursor.executemany(
        "INSERT INTO orders (customer_id, member_id, status, total_amount, shipping_city, weather_risk, urgent_flag, notes, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        orders_data
    )
    
    # Sipariş kalemleri
    for order_idx in range(len(orders_data)):
        order_id = order_idx + 1
        num_items = random.randint(1, 3)
        for _ in range(num_items):
            prod_id = random.randint(1, 13)
            qty = random.randint(1, 5)
            cursor.execute("SELECT current_price FROM products WHERE id=?", (prod_id,))
            row = cursor.fetchone()
            price = row[0] if row else 100
            cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, prod_id, qty, price)
            )
    
    # === FİYAT GEÇMİŞİ ===
    for prod_id in range(1, 14):
        cursor.execute("SELECT base_price, current_price FROM products WHERE id=?", (prod_id,))
        row = cursor.fetchone()
        if row:
            for days_ago in [60, 45, 30, 15, 7, 1]:
                change = random.uniform(-0.05, 0.08)
                old_p = row[0] * (1 + change)
                new_p = old_p * (1 + random.uniform(-0.02, 0.05))
                dt = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute(
                    "INSERT INTO price_history (product_id, old_price, new_price, reason, changed_at) VALUES (?, ?, ?, ?, ?)",
                    (prod_id, round(old_p, 2), round(new_p, 2), "Piyasa dalgalanması", dt)
                )
    
    # === BİLDİRİMLER ===
    notifications = [
        ("admin", None, "⚠️ Organik Gübre stoku kritik seviyede! (Hasan Öztürk: 8 çuval)", "warning"),
        ("admin", None, "⚠️ Ayşe Kaya'nın NPK Gübre stoku kritik! (5 çuval)", "warning"),
        ("admin", None, "🌧️ Kastamonu'da fırtına uyarısı - sevkiyatlar gecikebilir", "danger"),
        ("admin", None, "📊 Rakipte Safran stoku tükendi - fiyat artışı önerisi", "info"),
        ("admin", None, "🤝 İmece Fırsatı: Hasan'ın NPK Gübresi → Ayşe'nin ihtiyacı", "success"),
    ]
    cursor.executemany(
        "INSERT INTO notifications (target_type, target_id, message, notification_type) VALUES (?, ?, ?, ?)",
        notifications
    )
    
    # === AJAN LOGLARI (demo) ===
    agent_logs = [
        ("Orkestratör", "Niyet Analizi", "router", "128 nolu siparişim nerede?", '{"rag_required": false, "sql_required": true, "target_agent": "operation"}', "neutral", 120),
        ("Operasyon Ajanı", "SQL Sorgusu", "execute_sql", "SELECT * FROM orders WHERE id=128", "Sipariş #128: Kargoda, tahmini teslimat 2 gün", "neutral", 85),
        ("Orkestratör", "Niyet Analizi", "router", "Safran nasıl saklanır?", '{"rag_required": true, "sql_required": false, "target_agent": "communicator"}', "positive", 95),
        ("İletişim Ajanı", "RAG Sorgusu", "query_vector_db", "safran saklama koşulları", "Safran serin, kuru ve karanlık ortamda saklanmalıdır...", "positive", 210),
        ("Orkestratör", "Niyet Analizi", "router", "Kargom nerede kaldı rezalet!", '{"rag_required": false, "sql_required": true, "sentiment": "angry", "urgent": true}', "angry", 88),
        ("Operasyon Ajanı", "Acil Durum", "flag_urgent", "Müşteri sinirli - sipariş #45 gecikmiş", "Acil durum bayrağı kaldırıldı, admin bilgilendirildi", "angry", 150),
        ("Strateji Ajanı", "Stok Analizi", "analyze_sales_trend", "Son 30 günlük safran satışı", "Safran talebi %23 arttı, stok 15 güne yeter", "neutral", 340),
        ("Strateji Ajanı", "İmece Eşleştirme", "find_cooperative_match", "NPK Gübre fazlası/ihtiyacı", "Hasan(150 çuval fazla) → Ayşe(5 çuval, 20 ihtiyaç)", "positive", 180),
    ]
    for log in agent_logs:
        dt = (now - timedelta(minutes=random.randint(5, 480))).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            "INSERT INTO agent_logs (agent_name, action, tool_used, input_data, output_data, sentiment, duration_ms, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (*log, dt)
        )
    
    # === KOOPERATİF EŞLEŞTİRME ===
    matches = [
        (5, 3, 12, 30, "Öneri", "Hasan Bey'in 150 çuval NPK Gübresi var, Ayşe Hanım'ın 5 çuvalı kaldı. 30 çuval transfer önerisi."),
        (5, 3, 13, 15, "Öneri", "Hasan Bey'den Ayşe Hanım'a 15 çuval Organik Gübre transferi önerisi."),
    ]
    cursor.executemany(
        "INSERT INTO cooperative_matches (supplier_member_id, requester_member_id, product_id, quantity, status, message) VALUES (?, ?, ?, ?, ?, ?)",
        matches
    )
    
    conn.commit()
    conn.close()
    print("✅ Veritabanı başarıyla oluşturuldu ve demo verisi yüklendi!")


# === CRUD FONKSİYONLARI ===

def get_orders(status=None, limit=50):
    conn = get_connection()
    if status:
        rows = conn.execute(
            "SELECT o.*, c.name as customer_name FROM orders o JOIN customers c ON o.customer_id=c.id WHERE o.status=? ORDER BY o.created_at DESC LIMIT ?",
            (status, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT o.*, c.name as customer_name FROM orders o JOIN customers c ON o.customer_id=c.id ORDER BY o.created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_order_by_id(order_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT o.*, c.name as customer_name, c.phone as customer_phone FROM orders o JOIN customers c ON o.customer_id=c.id WHERE o.id=?",
        (order_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None

def update_order_status_db(order_id, new_status):
    conn = get_connection()
    conn.execute(
        "UPDATE orders SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (new_status, order_id)
    )
    conn.commit()
    conn.close()

def get_inventory(member_id=None):
    conn = get_connection()
    if member_id:
        rows = conn.execute(
            "SELECT i.*, p.name as product_name, p.current_price, p.category, m.name as member_name FROM inventory i JOIN products p ON i.product_id=p.id JOIN members m ON i.member_id=m.id WHERE i.member_id=? ORDER BY i.quantity/i.min_threshold ASC",
            (member_id,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT i.*, p.name as product_name, p.current_price, p.category, m.name as member_name FROM inventory i JOIN products p ON i.product_id=p.id JOIN members m ON i.member_id=m.id ORDER BY i.quantity/i.min_threshold ASC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_members():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM members WHERE active=1").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_products():
    conn = get_connection()
    rows = conn.execute("SELECT p.*, m.name as member_name FROM products p JOIN members m ON p.member_id=m.id").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_notifications(unread_only=False):
    conn = get_connection()
    if unread_only:
        rows = conn.execute("SELECT * FROM notifications WHERE is_read=0 ORDER BY created_at DESC").fetchall()
    else:
        rows = conn.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 20").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_agent_logs(limit=20):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM agent_logs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_agent_log(agent_name, action, tool_used, input_data, output_data, sentiment="neutral", duration_ms=100):
    conn = get_connection()
    conn.execute(
        "INSERT INTO agent_logs (agent_name, action, tool_used, input_data, output_data, sentiment, duration_ms) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (agent_name, action, tool_used, input_data, output_data, sentiment, duration_ms)
    )
    conn.commit()
    conn.close()

def add_notification(message, notification_type="info"):
    conn = get_connection()
    conn.execute(
        "INSERT INTO notifications (message, notification_type) VALUES (?, ?)",
        (message, notification_type)
    )
    conn.commit()
    conn.close()

def get_sales_data(days=30):
    conn = get_connection()
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    rows = conn.execute(
        "SELECT DATE(created_at) as date, SUM(total_amount) as daily_total, COUNT(*) as order_count FROM orders WHERE created_at >= ? GROUP BY DATE(created_at) ORDER BY date",
        (cutoff,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_order_status_counts():
    conn = get_connection()
    rows = conn.execute(
        "SELECT status, COUNT(*) as count FROM orders GROUP BY status"
    ).fetchall()
    conn.close()
    return {r["status"]: r["count"] for r in rows}

def get_cooperative_matches():
    conn = get_connection()
    rows = conn.execute(
        """SELECT cm.*, 
           s.name as supplier_name, s.city as supplier_city,
           r.name as requester_name, r.city as requester_city,
           p.name as product_name
           FROM cooperative_matches cm
           JOIN members s ON cm.supplier_member_id=s.id
           JOIN members r ON cm.requester_member_id=r.id
           JOIN products p ON cm.product_id=p.id
           ORDER BY cm.created_at DESC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_dashboard_stats():
    conn = get_connection()
    stats = {}
    
    # Toplam sipariş
    stats["total_orders"] = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    # Bugünkü siparişler
    today = datetime.now().strftime("%Y-%m-%d")
    stats["today_orders"] = conn.execute("SELECT COUNT(*) FROM orders WHERE DATE(created_at)=?", (today,)).fetchone()[0]
    # Toplam ciro
    stats["total_revenue"] = conn.execute("SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE status != 'İptal Edildi'").fetchone()[0]
    # Aktif siparişler
    stats["active_orders"] = conn.execute("SELECT COUNT(*) FROM orders WHERE status NOT IN ('Teslim Edildi', 'İptal Edildi')").fetchone()[0]
    # Acil siparişler
    stats["urgent_orders"] = conn.execute("SELECT COUNT(*) FROM orders WHERE urgent_flag=1 AND status NOT IN ('Teslim Edildi', 'İptal Edildi')").fetchone()[0]
    # Kritik stok
    stats["critical_stock"] = conn.execute("SELECT COUNT(*) FROM inventory WHERE quantity < min_threshold").fetchone()[0]
    # Üye sayısı
    stats["member_count"] = conn.execute("SELECT COUNT(*) FROM members WHERE active=1").fetchone()[0]
    # Okunmamış bildirimler
    stats["unread_notifications"] = conn.execute("SELECT COUNT(*) FROM notifications WHERE is_read=0").fetchone()[0]
    
    conn.close()
    return stats

# Başlangıçta DB'yi oluştur
if not os.path.exists(DB_PATH):
    init_database()
    seed_database()
elif os.path.getsize(DB_PATH) < 1000:
    init_database()
    seed_database()
