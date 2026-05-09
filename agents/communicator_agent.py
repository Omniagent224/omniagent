"""
agents/communicator_agent.py
=============================
Ajan A: Müşteri Deneyimi & Teknik Uzman
- Müşteriden gelen mesajları işler
- Sipariş sorguları için → Operation Agent'ı çağırır
- Bilgi sorguları için   → RAG motorunu kullanır
- Genel konuşmalar için → Gemini ile doğrudan yanıt üretir
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.gemini_client import ask_gemini, ask_gemini_with_context, classify_intent
from rag.rag_engine import query_rag
from database.db_manager import get_order_status, log_action

# Ajanın kimliğini tanımlayan sistem prompt
COMMUNICATOR_SYSTEM_PROMPT = """Sen OmniAgent'ın Müşteri Deneyimi Uzmanısın.
Bir KOBİ (Küçük ve Orta Büyüklükteki İşletme) için çalışıyorsun.
Görevin müşterilerin sorularını nazik, açık ve yararlı bir şekilde yanıtlamak.

Kuralların:
1. Her zaman Türkçe yanıt ver.
2. Kısa ve net ol. Gereksiz uzun cümleler kurma.
3. Sipariş bilgisi için sana verilen SQL verisini kullan.
4. Ürün bilgisi için sana verilen bağlam metnini kullan.
5. Bilmediğin şeyler için "Bu konuda sizi müdürümüze bağlayabilirim" de.
6. Müşteriye "beyefendi/hanımefendi" yerine ismiyle hitap et (isim biliniyorsa).
"""


def process_customer_message(message: str, customer_name: str = None) -> dict:
    """
    Ana işlem fonksiyonu.
    Müşteriden gelen mesajı alır, doğru ajana yönlendirir ve yanıt üretir.

    Dönüş:
    {
        "response": "Müşteriye verilecek yanıt",
        "intents": ["siparis_sorgulama", "bilgi_sorgulama"],
        "actions_taken": ["RAG sorgulandı", "Sipariş #128 kontrol edildi"]
    }
    """
    print(f"\n[Communicator Agent] Mesaj alındı: {message}")
    log_action("CommunicatorAgent", "mesaj_alindi", message[:100])

    # 1. Niyeti tespit et
    intent_data = classify_intent(message)
    intents = intent_data.get("intents", ["genel_konusma"])
    siparis_id = intent_data.get("siparis_id")
    product = intent_data.get("product")

    print(f"[Communicator Agent] Tespit edilen niyetler: {intents}")

    response_parts = []
    actions_taken = []

    # 2. Her niyet için ilgili işlemi yap

    # ── Sipariş Sorgulama ──────────────────────────────────────────────
    if "siparis_sorgulama" in intents:
        if siparis_id:
            order = get_order_status(siparis_id)
            if "error" not in order:
                status_map = {
                    "hazırlanıyor": "şu an hazırlanıyor 📦",
                    "kargoda":      "kargoya verildi ve yolda 🚚",
                    "teslim edildi":"teslim edildi ✅",
                    "iptal":        "iptal edildi ❌"
                }
                status_text = status_map.get(order["status"], order["status"])
                siparis_yanit = (
                    f"{siparis_id} numaralı siparişiniz ({order['product']}, "
                    f"{order['quantity']} adet) {status_text}."
                )
                if order.get("notes"):
                    siparis_yanit += f" Not: {order['notes']}"
                response_parts.append(siparis_yanit)
                actions_taken.append(f"Sipariş #{siparis_id} sorgulandı")
            else:
                response_parts.append(order["error"])
        else:
            # Sipariş numarası belirtilmemişse sor
            response_parts.append("Sipariş numaranızı paylaşır mısınız? (Örn: #128)")
            actions_taken.append("Sipariş no istendi")

    # ── Bilgi Sorgulama (RAG) ──────────────────────────────────────────
    if "bilgi_sorgulama" in intents:
        rag_context = query_rag(message)
        if "henüz doküman yok" not in rag_context and "bulunamadı" not in rag_context:
            bilgi_yanit = ask_gemini_with_context(
                system_prompt=COMMUNICATOR_SYSTEM_PROMPT,
                context=rag_context,
                user_message=message
            )
            response_parts.append(bilgi_yanit)
            actions_taken.append("RAG bilgi tabanı sorgulandı")
        else:
            response_parts.append("Bu konuda detaylı bilgiye şu an ulaşamıyorum, size en kısa sürede dönüş yapacağız.")
            actions_taken.append("RAG boş döndü")

    # ── Genel Konuşma ──────────────────────────────────────────────────
    if not response_parts or "genel_konusma" in intents:
        genel_yanit = ask_gemini(
            system_prompt=COMMUNICATOR_SYSTEM_PROMPT,
            user_message=message
        )
        response_parts.append(genel_yanit)
        actions_taken.append("Genel Gemini yanıtı üretildi")

    # 3. Parçaları birleştir
    final_response = "\n\n".join(response_parts)

    # Müşteri adı biliniyorsa kişiselleştir
    if customer_name and customer_name not in final_response:
        # İlk yanıtın başına isim ekle (her yanıtta değil)
        pass  # Zaten sistem promptta ele alınıyor

    log_action("CommunicatorAgent", "yanit_uretildi", final_response[:200])
    print(f"[Communicator Agent] Yanıt hazır: {final_response[:100]}...")

    return {
        "response": final_response,
        "intents": intents,
        "actions_taken": actions_taken,
        "intent_data": intent_data
    }


def process_voice_command(transcribed_text: str) -> dict:
    """
    Sesli depo komutunu işler.
    Örn: "Barkod 502, 5 adet eklendi" → stok güncelleme
    """
    print(f"[Communicator Agent] Sesli komut işleniyor: {transcribed_text}")

    # Sesli komut için özel niyet tespiti
    intent = classify_intent(transcribed_text)

    if "stok_guncelleme" in intent.get("intents", []):
        # Operation Agent'a yönlendir
        from agents.operation_agent import process_stock_command
        return process_stock_command(transcribed_text, intent)
    else:
        return process_customer_message(transcribed_text)


# ── Test ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Önce RAG ve DB'yi hazırla
    from database.db_manager import initialize_database, seed_demo_data
    from rag.rag_engine import load_documents_to_db

    initialize_database()
    seed_demo_data()
    load_documents_to_db()

    print("\n" + "="*60)
    print("TEST 1: Sipariş sorgulama")
    print("="*60)
    result = process_customer_message("128 nolu siparişim ne durumda?")
    print(f"Yanıt: {result['response']}")
    print(f"İşlemler: {result['actions_taken']}")

    print("\n" + "="*60)
    print("TEST 2: Bilgi sorgulama (RAG)")
    print("="*60)
    result = process_customer_message("Aldığım safranı nasıl saklamalıyım?")
    print(f"Yanıt: {result['response']}")
    print(f"İşlemler: {result['actions_taken']}")

    print("\n" + "="*60)
    print("TEST 3: Karma soru")
    print("="*60)
    result = process_customer_message(
        "128 nolu siparişim nerede? Bir de safranı nasıl saklamalıyım?"
    )
    print(f"Yanıt: {result['response']}")
    print(f"İşlemler: {result['actions_taken']}")