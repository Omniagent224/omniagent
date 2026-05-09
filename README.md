# 🤖 OmniAgent — KOBİ ve Kooperatifler için Otonom Ekosistem

## 📁 Proje Yapısı

```
omniagent/
│
├── .env                        ← API anahtarların buraya
├── .vscode/launch.json         ← VS Code çalıştırma kısayolları
├── requirements.txt            ← Tüm bağımlılıklar
├── setup.py                    ← İlk kurulum scripti (BURADAN BAŞLA)
├── orchestrator.py             ← Ana orkestratör (LangGraph)
├── whatsapp_webhook.py         ← WhatsApp webhook sunucusu (Flask)
│
├── agents/
│   ├── communicator_agent.py   ← Ajan A: Müşteri & Teknik Uzman
│   ├── operation_agent.py      ← Ajan B: Operasyon & Stok Şefi
│   └── supply_chain_agent.py   ← Ajan C: Tedarik & Strateji
│
├── database/
│   └── db_manager.py          ← SQLite veritabanı (sipariş, stok, log)
│
├── rag/
│   └── rag_engine.py          ← ChromaDB vektör arama motoru
│
├── utils/
│   ├── gemini_client.py       ← Google Gemini API wrapper
│   └── scheduler.py           ← Periyodik görev zamanlayıcısı
│
├── streamlit_app/
│   └── app.py                 ← Admin kontrol paneli (Streamlit)
│
└── data/
    ├── docs/                  ← RAG için ürün dokümanları (.txt)
    │   ├── safran_rehberi.txt
    │   └── urun_rehberleri.txt
    └── chroma_db/             ← ChromaDB vektör veritabanı (otomatik oluşur)
```

---

## 🚀 ADIM ADIM KURULUM

### ADIM 1 — Python ve VS Code

Python 3.10+ kurulu olmalı:
```bash
python --version   # 3.10 veya üstü olmalı
```

VS Code'da bu uzantıları kur:
- **Python** (Microsoft)
- **Pylance**

---

### ADIM 2 — Projeyi İndir ve Aç

```bash
# Klasörü VS Code'da aç
code omniagent/
```

---

### ADIM 3 — Sanal Ortam Oluştur

VS Code terminali aç (`Ctrl + J`) ve çalıştır:

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python -m venv venv
source venv/bin/activate
```

Aktivasyon başarılıysa terminalde `(venv)` görürsün.

---

### ADIM 4 — Bağımlılıkları Kur

```bash
pip install -r requirements.txt
```

Bu işlem 3-5 dakika sürebilir (sentence-transformers büyük bir pakettir).

---

### ADIM 5 — API Anahtarlarını Ayarla

`.env` dosyasını aç ve doldusr:

```
GEMINI_API_KEY=buraya_gercek_keyini_yaz
```

**Gemini API Key nasıl alınır:**
1. https://aistudio.google.com/app/apikey adresine git
2. Google hesabınla giriş yap
3. "Create API Key" tıkla
4. Kopyala → `.env` dosyasına yapıştır

*(Twilio ve OpenAI opsiyonel — sadece Streamlit demo için Gemini yeterli)*

---

### ADIM 6 — İlk Kurulum

```bash
python setup.py
```

Bu script:
- ✅ Veritabanını oluşturur ve demo veri ekler
- ✅ Ürün dokümanlarını ChromaDB'ye yükler
- ✅ Gemini API bağlantısını test eder
- ✅ Sistemi uçtan uca test eder

---

## 🖥️ ÇALIŞTIRMA

### Seçenek A: Admin Paneli (Streamlit) — EN KOLAY

```bash
streamlit run streamlit_app/app.py
```

Tarayıcıda `http://localhost:8501` açılır.
"💬 Canlı Chat (Demo)" sayfasında sistemi test edebilirsin.

**Demo mesajları dene:**
- `128 nolu siparişim nerede?`
- `Safranı nasıl saklamalıyım?`
- `128 nolu siparişim nerede? Bir de safranı nasıl saklıyım?`
- `10 kg domates depoya eklendi`

---

### Seçenek B: Terminal'den Test

```bash
python orchestrator.py
```

---

### Seçenek C: WhatsApp Webhook (Twilio Sandbox)

**Terminal 1:**
```bash
python whatsapp_webhook.py
```

**Terminal 2 (ngrok kur → https://ngrok.com/download):**
```bash
ngrok http 5000
```

Çıkan URL'yi (örn: `https://abc123.ngrok.io/whatsapp`) Twilio Console'a yapıştır:
- https://console.twilio.com → Messaging → Sandbox Settings → Webhook URL

---

## 🧪 TEK TEK TEST

Her modülü bağımsız test edebilirsin:

```bash
python database/db_manager.py      # Veritabanı ve demo veri
python rag/rag_engine.py           # RAG sorgusu testi
python utils/gemini_client.py      # Gemini API testi
python agents/communicator_agent.py # Ajan A testi
python agents/operation_agent.py   # Ajan B testi
python agents/supply_chain_agent.py # Ajan C testi
python orchestrator.py             # Tüm sistem testi
```

---

## ⚙️ VS Code Kısayolları

`.vscode/launch.json` sayesinde F5 ile direkt çalıştırabilirsin:
- Sol panelde "Run and Debug" → dropdown'dan seç → F5

---

## 🛠️ SORUN GİDERME

**"ModuleNotFoundError: No module named 'google'"**
```bash
pip install google-generativeai
```

**"chromadb kurulumunda hata"**
```bash
pip install chromadb --upgrade
```

**"sentence-transformers çok yavaş indiriliyor"**
İlk çalıştırmada model indirilir (~400MB). İkinci çalıştırmada önbellekten gelir.

**Gemini API hatası:**
- `.env` dosyasındaki key'in başında/sonunda boşluk olmadığından emin ol
- https://aistudio.google.com adresinde key'in aktif olduğunu kontrol et

---

## 🏗️ MİMARİ ÖZET

```
Kullanıcı (WhatsApp / Streamlit Chat)
         ↓
    Orkestratör (LangGraph)
    ├── Niyet Tespiti (Gemini)
    │
    ├── Communicator Agent
    │   ├── Sipariş sorguları → SQLite
    │   └── Bilgi sorguları   → ChromaDB (RAG)
    │
    ├── Operation Agent
    │   ├── Stok güncelleme → SQLite
    │   └── Kritik stok uyarısı → Scheduler
    │
    └── Supply Chain Agent
        ├── Talep analizi → Gemini
        ├── Tedarikçi e-postası → Gemini
        └── Proaktif bildirim → Twilio
```