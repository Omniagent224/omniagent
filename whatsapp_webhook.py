"""
whatsapp_webhook.py
====================
Twilio WhatsApp webhook sunucusu.
Müşteri WhatsApp'tan mesaj attığında bu endpoint tetiklenir,
orkestratörden yanıt alır ve Twilio ile geri gönderir.

ÇALIŞTIRMA:
    python whatsapp_webhook.py

Sonra ngrok ile dışarı aç:
    ngrok http 5000
    → Twilio Console'da WhatsApp sandbox webhook'una yapıştır
"""

import os
import sys
import requests
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
from dotenv import load_dotenv
from orchestrator import get_orchestrator

load_dotenv()

app = Flask(__name__)

# Twilio istemcisi (bildirim göndermek için)
twilio_client = Client(
    os.getenv("TWILIO_ACCOUNT_SID"),
    os.getenv("TWILIO_AUTH_TOKEN")
)
TWILIO_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")


@app.route("/health", methods=["GET"])
def health():
    """Sunucunun çalıştığını doğrulamak için basit endpoint."""
    return {"status": "ok", "service": "OmniAgent WhatsApp Webhook"}, 200


@app.route("/whatsapp", methods=["POST"])
def whatsapp_webhook():
    """
    Ana webhook endpoint.
    Twilio her mesaj geldiğinde buraya POST atar.
    """
    # Twilio'dan gelen verileri al
    incoming_msg  = request.values.get("Body", "").strip()
    from_number   = request.values.get("From", "")  # whatsapp:+905551234567
    num_media     = int(request.values.get("NumMedia", 0))
    media_url     = request.values.get("MediaUrl0", "")
    media_type    = request.values.get("MediaContentType0", "")

    print(f"\n📱 Yeni WhatsApp mesajı")
    print(f"   Gönderen: {from_number}")
    print(f"   Mesaj: {incoming_msg}")
    print(f"   Medya: {num_media} dosya")

    # Ses mesajı geldi mi?
    if num_media > 0 and "audio" in media_type:
        incoming_msg = transcribe_voice_message(media_url)
        print(f"   🎤 Ses → Metin: {incoming_msg}")

    if not incoming_msg:
        return str(MessagingResponse())

    # Orkestratöre gönder
    orchestrator = get_orchestrator()
    result = orchestrator.process(incoming_msg)
    response_text = result["response"]

    # Twilio TwiML yanıtı oluştur
    resp = MessagingResponse()
    resp.message(response_text)

    print(f"   ✅ Yanıt gönderildi: {response_text[:80]}...")
    return str(resp)


def transcribe_voice_message(media_url: str) -> str:
    """
    Twilio'dan gelen ses dosyasını Whisper ile metne çevirir.
    Whisper yoksa basit hata mesajı döner.
    """
    try:
        import openai
        openai_client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        # Twilio ses dosyasını indir
        auth = (
            os.getenv("TWILIO_ACCOUNT_SID"),
            os.getenv("TWILIO_AUTH_TOKEN")
        )
        audio_response = requests.get(media_url, auth=auth)

        # Geçici dosyaya kaydet
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f:
            f.write(audio_response.content)
            temp_path = f.name

        # Whisper'a gönder
        with open(temp_path, "rb") as audio_file:
            transcript = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="tr"
            )

        os.unlink(temp_path)  # Geçici dosyayı sil
        return transcript.text

    except Exception as e:
        print(f"   ⚠️  Ses dönüştürme hatası: {e}")
        return "Ses mesajı anlaşılamadı, lütfen yazarak tekrar deneyin."


def send_proactive_message(to_number: str, message: str):
    """
    Proaktif bildirim gönderir (scheduler tarafından çağrılır).
    to_number formatı: "+905551234567" (whatsapp: prefix'siz)
    """
    try:
        twilio_client.messages.create(
            from_=TWILIO_FROM,
            to=f"whatsapp:{to_number}",
            body=message
        )
        print(f"✅ Proaktif mesaj gönderildi: {to_number}")
    except Exception as e:
        print(f"❌ Mesaj gönderilemedi: {e}")


if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("DEBUG_MODE", "True").lower() == "true"

    print(f"""
╔══════════════════════════════════════════╗
║     OmniAgent WhatsApp Webhook           ║
╠══════════════════════════════════════════╣
║  Adres : http://localhost:{port}            ║
║  Webhook: /whatsapp                      ║
║  Sağlık : /health                        ║
╠══════════════════════════════════════════╣
║  Ngrok ile dışarı açmak için:            ║
║  $ ngrok http {port}                        ║
╚══════════════════════════════════════════╝
""")

    app.run(host="0.0.0.0", port=port, debug=debug)