# 🌾 AnadoluAI - Akıllı Tarım Kooperatifi Yönetim Sistemi

## Multi-Agent AI Destekli KOBİ Kooperatif Platformu

---

## 🚀 Hızlı Başlangıç

### Yöntem 1: Tek Tıkla (Windows)
```
BASLAT.bat dosyasına çift tıklayın
```

### Yöntem 2: Manuel
```bash
# 1. Bağımlılıkları yükle
py -m pip install streamlit plotly python-dotenv httpx pandas

# 2. Uygulamayı başlat
py -m streamlit run app.py
```

### Yöntem 3: Visual Studio / VS Code
1. Proje klasörünü VS Code ile açın
2. Terminal açın (Ctrl+`)
3. `py -m pip install streamlit plotly python-dotenv httpx pandas` çalıştırın
4. `py -m streamlit run app.py` çalıştırın
5. Tarayıcıda `http://localhost:8501` açılacaktır

---

## 📋 Sistem Mimarisi

```
┌─────────────────────────────────────────────────┐
│              ORKESTRATÖR (Router)                │
│         Niyet Analizi + Duygu Analizi            │
│     Intent Classification + Sentiment Routing    │
└─────────┬──────────┬──────────┬─────────────────┘
          │          │          │
    ┌─────▼────┐ ┌──▼───────┐ ┌▼──────────────┐
    │İletişim  │ │Operasyon │ │Strateji &     │
    │Ajanı     │ │Ajanı     │ │Analiz Ajanı   │
    │(RAG)     │ │(SQL)     │ │(İmece+Tahmin) │
    └─────┬────┘ └──┬───────┘ └┬──────────────┘
          │         │          │
    ┌─────▼────┐ ┌──▼───────┐ ┌▼──────────────┐
    │Bilgi     │ │SQLite DB │ │Analiz &       │
    │Tabanı    │ │Stok/Sip. │ │Raporlama      │
    │(RAG KB)  │ │Yönetimi  │ │Kooperatif     │
    └──────────┘ └──────────┘ └───────────────┘
```

## 🤖 Ajanlar ve Araçları

### 1. İletişim Ajanı (Communicator)
- `query_vector_db()` - Bilgi tabanı sorgusu (RAG)
- Safran, zeytin, bal, tarım bilgileri

### 2. Operasyon Ajanı (Operation)
- `execute_sql()` - Veritabanı sorgusu
- `update_order_status()` - Sipariş durumu güncelleme
- `check_weather()` - Hava durumu kontrolü (sevkiyat riski)
- `flag_urgent()` - Acil durum bayrağı

### 3. Strateji Ajanı (Supply Chain & Insights)
- `analyze_sales_trend()` - Satış trend analizi
- `draft_supplier_email()` - Tedarikçi mail taslağı
- `find_cooperative_match()` - Kooperatif imece eşleştirme
- `check_competitor_prices()` - Rakip fiyat kontrolü

## ✨ Özellikler

| Özellik | Durum |
|---------|-------|
| Orkestratör (Intent Router) | ✅ |
| Duygu Analizi (Sentiment) | ✅ |
| RAG Bilgi Tabanı | ✅ |
| SQL Veritabanı (Stok/Sipariş) | ✅ |
| Sipariş State Machine | ✅ |
| WhatsApp Simülatörü (Chat) | ✅ |
| Admin Dashboard | ✅ |
| Ajan Log Takibi | ✅ |
| Tahminlemeli Sevkiyat (Hava) | ✅ |
| Dinamik Fiyatlandırma | ✅ |
| Kooperatif İmece Eşleştirme | ✅ |
| Acil Durum Yönetimi | ✅ |

## 🛠️ Teknolojiler
- **Python 3.9+**
- **Streamlit** - Admin paneli
- **SQLite** - Veritabanı
- **Plotly** - İnteraktif grafikler
- **Kural Tabanlı AI** - Niyet/duygu analizi (ücretsiz, API gerektirmez)

## 📁 Dosya Yapısı
```
kobi-kooperatif-ai/
├── app.py            # Streamlit UI (6 sayfalı dashboard)
├── orchestrator.py   # Orkestratör + Router + Ajan dispatch
├── database.py       # SQLite şema + seed data + CRUD
├── config.py         # Konfigürasyon + mock data
├── requirements.txt  # Python bağımlılıkları
├── BASLAT.bat        # Tek tıkla çalıştırma
└── README.md         # Bu dosya
```
