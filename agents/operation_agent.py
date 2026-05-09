"""
agents/operation_agent.py
==========================
Ajan B: Operasyon & Üretim Şefi
- Stok güncelleme (ekle / çıkar / sorgula)
- Sipariş durumu güncelleme
- Kritik stok tespiti ve bildirim
- Sesli depo komutlarını SQL'e çevirme
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.gemini_client import ask_gemini
from database.db_manager import (
    get_stock_level, get_all_stock, get_critical_stock,
    update_stock, update_order_status, get_order_status, log_action
)

OPERATION_SYSTEM_PROMPT = """Sen OmniAgent'ın Operasyon Şefisin.
Depodaki stok hareketlerini yönetir, sipariş durumlarını güncellersin.
Her zaman Türkçe ve kısa yanıt ver.
İşlemleri onaylarken net ve kesin ol (örn: "✅ 10 adet domates stoka eklendi.").
"""


def process_stock_command(command: str, intent_data: dict = None) -> dict:
    """
    Sesli veya yazılı stok komutunu işler.
    Örn: "Barkod PRD002, 50 kg domates eklendi"
         "10 adet zeytinyağı çıkışı yap"
    """
    print(f"[Operation Agent] Stok komutu işleniyor: {command}")

    # Gemini ile komutu ayrıştır
    parse_prompt = f"""Aşağıdaki depo komutunu ayrıştır ve JSON döndür.

Komut: "{command}"

JSON formatı:
{{
  "operation": "add" veya "subtract" veya "set",
  "product_id": "PRD001" gibi ürün kodu (bilmiyorsan null),
  "product_name": "domates" gibi ürün adı,
  "quantity": sayı,
  "confidence": 0-1 arası güven skoru
}}

Sadece JSON döndür."""

    try:
        import json
        from utils.gemini_client import get_gemini_model
        model = get_gemini_model()
        response = model.generate_content(parse_prompt)
        
        text = response.text.strip()
        if "```" in text:
            parts = text.split("```")
            text = parts[1].strip()
            if text.startswith("json"):
                text = text[4:].strip()
        
        parsed = json.loads(text)
    except Exception as e:
        return {"success": False, "message": f"Komut anlaşılamadı: {str(e)}"}

    # Ürünü bul
    product_name = parsed.get("product_name", "")
    stock_info = get_stock_level(product_name) if product_name else {"error": "ürün adı bulunamadı"}

    if "error" in stock_info:
        return {
            "success": False,
            "message": f"'{product_name}' stokta bulunamadı. Ürün adını kontrol edin."
        }

    product_id = stock_info["product_id"]
    quantity = parsed.get("quantity", 0)
    operation = parsed.get("operation", "add")

    # Stoku güncelle
    update_stock(product_id, quantity, operation)

    # Güncel durumu al
    updated = get_stock_level(product_name)

    # Kritik mi kontrol et
    is_critical = updated["quantity"] <= updated["threshold"]
    warning = f" ⚠️ KRİTİK STOK! ({updated['quantity']} {updated['unit']} kaldı)" if is_critical else ""

    op_text = {"add": "eklendi", "subtract": "çıkartıldı", "set": "olarak ayarlandı"}[operation]
    message = (
        f"✅ {quantity} {updated['unit']} {stock_info['product_name']} stoka {op_text}. "
        f"Güncel stok: {updated['quantity']} {updated['unit']}.{warning}"
    )

    log_action("OperationAgent", "stok_guncelleme", message)

    return {
        "success": True,
        "message": message,
        "product": updated,
        "is_critical": is_critical
    }


def check_and_alert_critical_stock() -> list:
    """
    Kritik stok seviyesindeki ürünleri kontrol eder.
    Scheduler tarafından periyodik olarak çağrılır.
    Uyarı mesajlarının listesini döner.
    """
    critical_items = get_critical_stock()
    alerts = []

    for item in critical_items:
        alert_msg = (
            f"⚠️ KRİTİK STOK UYARISI\n"
            f"Ürün: {item['product_name']}\n"
            f"Mevcut: {item['quantity']} {item['unit']}\n"
            f"Eşik: {item['threshold']} {item['unit']}\n"
            f"Lütfen tedarik sürecini başlatın."
        )
        alerts.append({
            "product": item["product_name"],
            "quantity": item["quantity"],
            "threshold": item["threshold"],
            "message": alert_msg
        })
        log_action("OperationAgent", "kritik_stok_uyarisi", item["product_name"])

    return alerts


def get_stock_summary() -> str:
    """Admin paneli veya rapor için stok özeti üretir."""
    all_stock = get_all_stock()
    critical = [s for s in all_stock if s["quantity"] <= s["threshold"]]

    summary_lines = [f"📦 STOK DURUMU ({len(all_stock)} ürün):\n"]
    for item in all_stock:
        status = "⚠️" if item["quantity"] <= item["threshold"] else "✅"
        summary_lines.append(
            f"{status} {item['product_name']}: {item['quantity']} {item['unit']}"
            f" (eşik: {item['threshold']})"
        )

    if critical:
        summary_lines.append(f"\n🚨 {len(critical)} ürün kritik seviyede!")

    return "\n".join(summary_lines)


def update_order(order_id: int, new_status: str) -> dict:
    """Sipariş durumunu günceller ve onay döner."""
    result = update_order_status(order_id, new_status)
    log_action("OperationAgent", "siparis_guncelleme", f"#{order_id} → {new_status}")
    return {
        "success": True,
        "message": f"✅ #{order_id} numaralı siparişin durumu '{new_status}' olarak güncellendi."
    }


# ── Test ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from database.db_manager import initialize_database, seed_demo_data
    initialize_database()
    seed_demo_data()

    print("\n" + "="*60)
    print("TEST 1: Sesli stok komutu")
    print("="*60)
    result = process_stock_command("10 kg domates eklendi depoya")
    print(result["message"])

    print("\n" + "="*60)
    print("TEST 2: Kritik stok kontrolü")
    print("="*60)
    alerts = check_and_alert_critical_stock()
    for alert in alerts:
        print(alert["message"])
        print("---")

    print("\n" + "="*60)
    print("TEST 3: Stok özeti")
    print("="*60)
    print(get_stock_summary())