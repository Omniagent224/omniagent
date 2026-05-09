"""
utils/gemini_client.py
======================
Google Gemini API istemcisi.
Tüm ajanlar bu modülü kullanarak Gemini'ye istek gönderir.
"""

import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Gemini'yi API anahtarıyla yapılandır
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def get_gemini_model(model_name: str = "gemini-1.5-flash"):
    """
    Gemini modeli döner.
    - gemini-1.5-flash  → Hızlı, ekonomik (demo için ideal)
    - gemini-1.5-pro    → Daha güçlü, daha pahalı
    """
    generation_config = genai.GenerationConfig(
        temperature=0.2,        # Düşük = tutarlı/deterministik (ajan için şart)
        max_output_tokens=1024,
        top_p=0.8,
    )
    model = genai.GenerativeModel(
        model_name=model_name,
        generation_config=generation_config
    )
    return model


def ask_gemini(system_prompt: str, user_message: str, model_name: str = "gemini-1.5-flash") -> str:
    """
    Gemini'ye tek seferlik soru sorar ve yanıt döner.

    Parametreler:
        system_prompt : Ajanın kim olduğunu ve ne yapması gerektiğini tanımlar
        user_message  : Kullanıcıdan gelen mesaj
        model_name    : Kullanılacak Gemini modeli

    Dönüş:
        Gemini'nin yanıtı (str)
    """
    model = get_gemini_model(model_name)

    # Gemini'de system prompt, içerik olarak eklenir
    full_prompt = f"""{system_prompt}

---

Kullanıcı Mesajı: {user_message}

---

Yanıtın:"""

    try:
        response = model.generate_content(full_prompt)
        return response.text.strip()
    except Exception as e:
        return f"Gemini API hatası: {str(e)}"


def ask_gemini_with_context(
    system_prompt: str,
    context: str,
    user_message: str,
    model_name: str = "gemini-1.5-flash"
) -> str:
    """
    Ek bağlam (context) ile Gemini'ye soru sorar.
    RAG sistemiyle kullanılan versiyon.

    Parametreler:
        system_prompt : Ajan tanımı
        context       : RAG'dan gelen ilgili doküman parçaları
        user_message  : Kullanıcı sorusu
    """
    model = get_gemini_model(model_name)

    full_prompt = f"""{system_prompt}

---

İLGİLİ BAĞLAM BİLGİSİ (Bu bilgiyi kullanarak yanıt ver):
{context}

---

Kullanıcı Sorusu: {user_message}

---

Önemli: Yanıtı yalnızca yukarıdaki bağlam bilgisine dayanarak ver.
Bağlamda olmayan bilgi için "Bu konuda bilgim bulunmuyor" de.

Yanıtın:"""

    try:
        response = model.generate_content(full_prompt)
        return response.text.strip()
    except Exception as e:
        return f"Gemini API hatası: {str(e)}"


def classify_intent(message: str) -> dict:
    """
    Kullanıcı mesajını sınıflandırır.
    Orkestratör bu fonksiyonu kullanarak hangi ajana yönlendireceğine karar verir.

    Dönüş formatı:
    {
        "intents": ["siparis", "bilgi"],   # tespit edilen niyetler
        "siparis_id": 128,                 # varsa sipariş numarası
        "product": "safran",               # varsa ürün adı
        "is_voice_command": false          # sesli depo komutu mu?
    }
    """
    model = get_gemini_model()

    prompt = f"""Aşağıdaki müşteri mesajını analiz et ve JSON formatında sınıflandır.

Mesaj: "{message}"

Şu niyetleri tespit et:
- "siparis_sorgulama" : Sipariş durumu sorgulama (örn: siparişim nerede, kargom ne zaman gelir)
- "stok_sorgulama"   : Stok veya fiyat sorgulama
- "bilgi_sorgulama"  : Ürün saklama/kullanım bilgisi (örn: nasıl saklarım, farkı nedir)
- "stok_guncelleme"  : Stok ekleme/çıkarma komutu (depo personeli)
- "siparis_guncelleme": Sipariş durumu güncelleme
- "genel_konusma"    : Selam, teşekkür gibi genel mesajlar

Yalnızca geçerli JSON döndür, başka bir şey yazma. Örnek format:
{{
  "intents": ["siparis_sorgulama"],
  "siparis_id": 128,
  "product": null,
  "quantity": null,
  "is_voice_command": false
}}"""

    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Markdown bloklarını temizle ve güvenli JSON ayıkla
        import json
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:].strip()
            text = text.split("```")[0].strip()
            
        return json.loads(text)
    except Exception as e:
        # Hata durumunda güvenli varsayılan
        return {
            "intents": ["genel_konusma"],
            "siparis_id": None,
            "product": None,
            "quantity": None,
            "is_voice_command": False
        }


# ── Test ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🔑 Gemini bağlantısı test ediliyor...")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "buraya_gemini_api_keyini_yaz":
        print("❌ GEMINI_API_KEY bulunamadı! .env dosyasını düzenle.")
    else:
        yanit = ask_gemini(
            system_prompt="Sen yardımcı bir asistansın.",
            user_message="Merhaba, nasılsın?"
        )
        print(f"✅ Gemini yanıtı: {yanit}")

        print("\n🧪 Intent tespiti test ediliyor...")
        intent = classify_intent("128 nolu siparişim nerede? Bir de safranı nasıl saklamalıyım?")
        print(f"Intent: {intent}")