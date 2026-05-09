"""
setup.py
========
İlk kurulum scripti.
Çalıştır: python setup.py

Ne yapar:
1. Veritabanını oluşturur ve demo veriyi ekler
2. RAG sistemini başlatır (dokümanları yükler)
3. Gemini API bağlantısını test eder
4. Her şeyin çalıştığını doğrular
"""

import sys
import os

# Proje kökünü Python yoluna ekle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def check_env():
    """Ortam değişkenlerini kontrol eder."""
    from dotenv import load_dotenv
    load_dotenv()

    print("\n" + "="*50)
    print("1️⃣  ORTAM DEĞİŞKENLERİ KONTROLÜ")
    print("="*50)

    required = {
        "GEMINI_API_KEY": "Google Gemini API (zorunlu)"
    }
    optional = {
        "TWILIO_ACCOUNT_SID": "Twilio WhatsApp (opsiyonel)",
        "TWILIO_AUTH_TOKEN":  "Twilio Auth Token (opsiyonel)",
        "OPENAI_API_KEY":     "OpenAI Whisper STT (opsiyonel)"
    }

    all_ok = True
    for key, desc in required.items():
        val = os.getenv(key, "")
        if val and val != f"buraya_{key.lower()}_yaz":
            print(f"  ✅ {key} [{desc}]")
        else:
            print(f"  ❌ {key} EKSİK! [{desc}]")
            all_ok = False

    for key, desc in optional.items():
        val = os.getenv(key, "")
        if val and "buraya_" not in val:
            print(f"  ✅ {key} [{desc}]")
        else:
            print(f"  ⚠️  {key} ayarlanmamış [{desc}]")

    return all_ok


def setup_database():
    """Veritabanını oluşturur."""
    print("\n" + "="*50)
    print("2️⃣  VERİTABANI KURULUMU")
    print("="*50)

    from database.db_manager import initialize_database, seed_demo_data, get_all_stock, get_all_orders
    initialize_database()
    seed_demo_data()

    stock = get_all_stock()
    orders = get_all_orders()
    print(f"  ✅ {len(stock)} ürün, {len(orders)} sipariş yüklendi")


def setup_rag():
    """RAG sistemini başlatır."""
    print("\n" + "="*50)
    print("3️⃣  RAG SİSTEMİ KURULUMU")
    print("="*50)

    from rag.rag_engine import load_documents_to_db, query_rag, get_collection
    load_documents_to_db()

    # Test sorgusu
    col = get_collection()
    count = col.count()
    print(f"  ✅ {count} doküman parçası ChromaDB'de")

    if count > 0:
        result = query_rag("safranı nasıl saklarım")
        if "bulunamadı" not in result:
            print("  ✅ RAG sorgusu başarılı")
        else:
            print("  ⚠️  RAG sorgusu sonuç döndürmedi")


def test_gemini():
    """Gemini API bağlantısını test eder."""
    print("\n" + "="*50)
    print("4️⃣  GEMİNİ API TESTİ")
    print("="*50)

    try:
        from utils.gemini_client import ask_gemini
        response = ask_gemini(
            system_prompt="Kısa yanıt ver.",
            user_message="Merhaba, 1+1 kaçtır?"
        )
        if "hata" in response.lower() or "error" in response.lower():
            print(f"  ❌ Gemini hatası: {response}")
            return False
        else:
            print(f"  ✅ Gemini yanıtı: {response[:80]}")
            return True
    except Exception as e:
        print(f"  ❌ Gemini bağlanamadı: {e}")
        return False


def test_orchestrator():
    """Orkestratörü uçtan uca test eder."""
    print("\n" + "="*50)
    print("5️⃣  ORKESTRATÖR TESTİ")
    print("="*50)

    from orchestrator import OmniAgentOrchestrator
    orch = OmniAgentOrchestrator()

    tests = [
        ("128 nolu siparişim nerede?", "siparis"),
        ("Safranı nasıl saklamalıyım?", "bilgi"),
    ]

    for message, test_type in tests:
        result = orch.process(message)
        if result["success"] and result["response"]:
            print(f"  ✅ [{test_type}] Yanıt: {result['response'][:60]}...")
        else:
            print(f"  ❌ [{test_type}] Başarısız: {result.get('error', 'bilinmeyen')}")


def print_next_steps():
    """Kurulum sonrası sonraki adımları gösterir."""
    print("\n" + "="*50)
    print("🚀 KURULUM TAMAMLANDI!")
    print("="*50)
    print("""
Sistemi çalıştırmak için:

  📊 Admin Paneli (Streamlit):
     streamlit run streamlit_app/app.py

  📱 WhatsApp Webhook (Twilio):
     python whatsapp_webhook.py
     # Sonra yeni terminalde:
     ngrok http 5000

  🔧 Sadece Orkestratörü Test Et:
     python orchestrator.py

  📦 Veritabanı Kontrol:
     python database/db_manager.py

  🔍 RAG Test:
     python rag/rag_engine.py
""")


# ── Ana çalıştırma ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("╔══════════════════════════════════════════╗")
    print("║     OmniAgent - İlk Kurulum              ║")
    print("╚══════════════════════════════════════════╝")

    env_ok = check_env()

    setup_database()
    setup_rag()

    if env_ok:
        gemini_ok = test_gemini()
        if gemini_ok:
            test_orchestrator()
    else:
        print("\n⚠️  GEMINI_API_KEY eksik! .env dosyasını düzenleyip tekrar çalıştır.")
        print("   https://aistudio.google.com/app/apikey adresinden ücretsiz key alabilirsin.")

    print_next_steps()