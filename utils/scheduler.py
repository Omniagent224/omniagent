"""
utils/scheduler.py
==================
Arka planda çalışan görev zamanlayıcısı.
Periyodik stok kontrolleri ve proaktif bildirimler için.

ÇALIŞTIRMA (WhatsApp webhook ile beraber):
    whatsapp_webhook.py zaten bunu import eder.
    Ayrı çalıştırmak için:
    python utils/scheduler.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv

load_dotenv()

MANAGER_NUMBER = os.getenv("MANAGER_WHATSAPP", "").replace("whatsapp:", "")

scheduler = BackgroundScheduler()


def job_check_critical_stock():
    """
    Her saat başı çalışır.
    Kritik stok varsa yöneticiye WhatsApp mesajı gönderir.
    """
    from agents.operation_agent import check_and_alert_critical_stock
    alerts = check_and_alert_critical_stock()

    if alerts and MANAGER_NUMBER:
        try:
            from whatsapp_webhook import send_proactive_message
            for alert in alerts:
                send_proactive_message(MANAGER_NUMBER, alert["message"])
        except ImportError:
            # Standalone çalışıyorsa sadece logla
            for alert in alerts:
                print(f"[Scheduler] Bildirim: {alert['message']}")


def job_daily_supply_risk():
    """
    Her gün sabah 8'de çalışır.
    Tedarik riski analizi yapıp yöneticiye özetler.
    """
    from agents.supply_chain_agent import detect_supply_risk, analyze_demand_forecast

    risks = detect_supply_risk()
    if risks:
        risk_summary = f"📊 GÜNLÜK TEDARİK RİSKİ ({len(risks)} ürün):\n"
        for r in risks:
            risk_summary += f"• {r['product']}: {r['risk_level']}\n"

        if MANAGER_NUMBER:
            try:
                from whatsapp_webhook import send_proactive_message
                send_proactive_message(MANAGER_NUMBER, risk_summary)
            except ImportError:
                print(f"[Scheduler] Günlük risk: {risk_summary}")


def start_scheduler():
    """Zamanlayıcıyı başlatır."""
    if scheduler.running:
        return

    # Her saat stok kontrol
    scheduler.add_job(
        job_check_critical_stock,
        "interval",
        hours=1,
        id="stock_check",
        replace_existing=True
    )

    # Her gün 08:00'de tedarik analizi
    scheduler.add_job(
        job_daily_supply_risk,
        "cron",
        hour=8,
        minute=0,
        id="daily_supply_risk",
        replace_existing=True
    )

    scheduler.start()
    print("✅ Zamanlayıcı başlatıldı.")
    print("   - Stok kontrolü: her 1 saatte bir")
    print("   - Tedarik analizi: her gün 08:00")


def stop_scheduler():
    """Zamanlayıcıyı durdurur."""
    if scheduler.running:
        scheduler.shutdown()
        print("⛔ Zamanlayıcı durduruldu.")


# ── Test / Standalone çalıştırma ──────────────────────────────────────────────
if __name__ == "__main__":
    import time
    from database.db_manager import initialize_database, seed_demo_data
    initialize_database()
    seed_demo_data()

    print("🚀 Scheduler test modu başlatıldı...")
    print("   Manuel tetikleme yapılıyor...\n")

    job_check_critical_stock()
    print("\n30 saniye çalışıyor, Ctrl+C ile dur...")

    start_scheduler()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_scheduler()