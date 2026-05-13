"""
agents/supply_chain_agent.py
=============================
Ajan C: Stratejik Analiz & Tedarik
- Talep tahmini ve öngörüsel analiz
- Tedarikçi e-posta taslağı hazırlama
- Rakip ve fiyat analizi
- Gecikme tespiti ve proaktif bildirim
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.gemini_client import ask_gemini
from database.db_manager import get_all_stock, get_all_orders, get_critical_stock, log_action

SUPPLY_CHAIN_SYSTEM_PROMPT = """Sen OmniAgent'ın Tedarik Zinciri ve Strateji Uzmanısın.
Görevin:
1. Stok ve satış verilerini analiz edip öneri sunmak
2. Tedarikçilere profesyonel e-posta taslakları hazırlamak  
3. Proaktif uyarılar ve iş zekası raporları üretmek

Her zaman Türkçe yaz. İş önerilerini somut ve rakamsal yap.
"""


def analyze_demand_forecast() -> str:
    """
    Mevcut sipariş ve stok verilerine bakarak
    talep tahmini ve öneri üretir.
    """
    all_orders = get_all_orders()
    all_stock = get_all_stock()
    critical = get_critical_stock()

    # Ürün bazında sipariş sayısı
    product_orders = {}
    for order in all_orders:
        p = order["product"]
        product_orders[p] = product_orders.get(p, 0) + order["quantity"]

    # En çok sipariş alan ürünler
    top_products = sorted(product_orders.items(), key=lambda x: x[1], reverse=True)[:3]

    # Gemini'ye analiz yaptır
    data_summary = f"""
Toplam sipariş sayısı: {len(all_orders)}
En çok satan ürünler: {top_products}
Kritik stok ürünleri: {[c['product_name'] for c in critical]}
Tüm stok durumu: {[(s['product_name'], s['quantity'], s['unit']) for s in all_stock]}
"""

    analysis = ask_gemini(
        system_prompt=SUPPLY_CHAIN_SYSTEM_PROMPT,
        user_message=f"""Aşağıdaki işletme verilerini analiz et ve 3-5 maddelik somut öneri sun:

{data_summary}

Şunları içer:
1. Hangi ürüne öncelik verilmeli?
2. Kritik stok için ne yapılmalı?
3. Talep tahmini (önümüzdeki hafta için)
4. Kâr marjı önerisi varsa belirt
"""
    )

    log_action("SupplyChainAgent", "talep_analizi", "Analiz tamamlandı")
    return analysis


def draft_supplier_email(product_name: str, quantity: int, urgency: str = "normal") -> str:
    """
    Tedarikçi için otomatik e-posta taslağı hazırlar.

    urgency: "acil" | "normal" | "planlı"
    """
    urgency_text = {
        "acil": "ACİL - Stok Tükeniyor",
        "normal": "Stok Yenileme Talebi",
        "planlı": "Planlı Sipariş"
    }.get(urgency, "Stok Yenileme Talebi")

    email = ask_gemini(
        system_prompt="""Sen profesyonel bir işletme yazışma asistanısın.
Tedarikçilere yazılacak kısa, profesyonel Türkçe e-postalar hazırlarsın.""",
        user_message=f"""Şu parametrelerle bir tedarikçi e-postası yaz:
- Konu: {urgency_text}
- Ürün: {product_name}
- Talep edilen miktar: {quantity}
- Aciliyet: {urgency}

E-posta profesyonel, kısa ve net olsun. Gönderen: OmniAgent Satın Alma"""
    )

    log_action("SupplyChainAgent", "email_taslagi", f"{product_name} - {quantity} adet")
    return email


def detect_supply_risk() -> list:
    """
    Tedarik zinciri risklerini tespit eder.
    Kritik stok + yüksek sipariş hacmi = yüksek risk
    """
    critical = get_critical_stock()
    all_orders = get_all_orders("hazırlanıyor")

    risks = []
    for c_item in critical:
        # Bu ürün için bekleyen sipariş var mı?
        pending_orders = [
            o for o in all_orders
            if c_item["product_name"].lower() in o["product"].lower()
        ]
        risk_level = "YÜKSEK" if pending_orders else "ORTA"
        risks.append({
            "product": c_item["product_name"],
            "current_stock": c_item["quantity"],
            "pending_orders": len(pending_orders),
            "risk_level": risk_level,
            "recommendation": f"{'Acil tedarik' if risk_level == 'YÜKSEK' else 'Planlı tedarik'} gerekli"
        })

    return risks


def proactive_customer_message(order_id: int, delay_reason: str) -> str:
    """
    Kargo gecikmesi durumunda müşteriye gönderilecek
    proaktif özür mesajı üretir.
    """
    from database.db_manager import get_order_status
    order = get_order_status(order_id)
    if "error" in order:
        return "Sipariş bulunamadı."

    message = ask_gemini(
        system_prompt="""Sen müşteri ilişkileri uzmanısın. 
Gecikme mesajlarını empatiyle ama kısa yaz. Her zaman Türkçe.""",
        user_message=f"""Müşteriye kısa bir kargo gecikmesi özür mesajı yaz:
- Müşteri adı: {order['customer_name']}
- Ürün: {order['product']}
- Gecikme nedeni: {delay_reason}
- Telafi olarak %10 indirim kodu öner: GECIKME10

Mesaj WhatsApp'a gidecek, 2-3 cümle yeterli."""
    )

    log_action("SupplyChainAgent", "proaktif_bildirim", f"Sipariş #{order_id}")
    return message


def competitive_pricing_suggestion(product_name: str, current_price: float) -> str:
    """
    Rakip analizi simülasyonu + fiyat önerisi.
    Gerçek projede bu kısma web scraping veya fiyat API'si entegre edilir.
    """
    suggestion = ask_gemini(
        system_prompt=SUPPLY_CHAIN_SYSTEM_PROMPT,
        user_message=f"""Bir KOBİ için fiyat stratejisi öner:
- Ürün: {product_name}
- Mevcut fiyat: {current_price} TL
- Senaryo: Büyük rakipte stok tükendi

Bu fırsatı nasıl değerlendirmeli?
- Fiyat artışı yapılmalı mı? Ne kadar?
- Yoksa trafik çekmek için kampanya mı?
3-4 cümle, somut rakam ver."""
    )

    log_action("SupplyChainAgent", "fiyat_analizi", product_name)
    return suggestion


# ── Test ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from database.db_manager import initialize_database, seed_demo_data
    initialize_database()
    seed_demo_data()

    print("\n" + "="*60)
    print("TEST 1: Talep tahmini ve analiz")
    print("="*60)
    print(analyze_demand_forecast())

    print("\n" + "="*60)
    print("TEST 2: Tedarikçi e-posta taslağı")
    print("="*60)
    print(draft_supplier_email("Organik Bal", 50, urgency="acil"))

    print("\n" + "="*60)
    print("TEST 3: Tedarik riski tespiti")
    print("="*60)
    risks = detect_supply_risk()
    for r in risks:
        print(f"🔴 {r['product']} | Risk: {r['risk_level']} | Öneri: {r['recommendation']}")

    print("\n" + "="*60)
    print("TEST 4: Proaktif müşteri mesajı")
    print("="*60)
    print(proactive_customer_message(128, "Kargo şubede yoğunluk"))