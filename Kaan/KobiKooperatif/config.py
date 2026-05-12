"""
AnadoluAI - Akıllı Tarım Kooperatifi Yönetim Sistemi
Konfigürasyon dosyası
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "kobi_cooperative.db"
CHROMA_PATH = BASE_DIR / "chroma_db"
DOCUMENTS_DIR = BASE_DIR / "documents"

# Uygulama ayarları
APP_NAME = "AnadoluAI"
APP_SUBTITLE = "Akıllı Tarım Kooperatifi Yönetim Sistemi"
APP_VERSION = "1.0.0"

# Sipariş durumları
ORDER_STATUSES = [
    "Yeni",
    "Onay Bekliyor",
    "Hazırlanıyor",
    "Kargoda",
    "Teslim Edildi",
    "İptal Edildi",
]

# Duygu durumu eşikleri
SENTIMENT_KEYWORDS = {
    "angry": ["rezalet", "skandal", "berbat", "saçmalık", "iğrenç", "kötü", "sinir", "şikayet", "utanç", "felaket", "nerede kaldı", "geç kaldı"],
    "negative": ["sorun", "problem", "gecikme", "hata", "yanlış", "eksik", "bozuk", "kırık", "memnun değil", "hayal kırıklığı"],
    "positive": ["teşekkür", "mükemmel", "harika", "süper", "güzel", "memnun", "başarılı", "bravo", "tebrik"],
}

# Hava durumu mock verisi
WEATHER_DATA = {
    "Karabük": {"durum": "Yağmurlu", "sicaklik": 12, "risk": "orta"},
    "Muğla": {"durum": "Güneşli", "sicaklik": 28, "risk": "düşük"},
    "Antalya": {"durum": "Güneşli", "sicaklik": 32, "risk": "düşük"},
    "Kastamonu": {"durum": "Fırtınalı", "sicaklik": 8, "risk": "yüksek"},
    "Konya": {"durum": "Parçalı Bulutlu", "sicaklik": 18, "risk": "düşük"},
    "İstanbul": {"durum": "Yağmurlu", "sicaklik": 15, "risk": "orta"},
    "Ankara": {"durum": "Güneşli", "sicaklik": 22, "risk": "düşük"},
}

# Rakip fiyat mock verisi
COMPETITOR_DATA = {
    "Safran (1kg)": {"rakip_fiyat": 285000, "rakip_stok": 0},
    "Zeytinyağı (5L)": {"rakip_fiyat": 1800, "rakip_stok": 45},
    "Organik Bal (1kg)": {"rakip_fiyat": 950, "rakip_stok": 12},
    "Buğday Tohumu (50kg)": {"rakip_fiyat": 3200, "rakip_stok": 0},
    "NPK Gübre (25kg)": {"rakip_fiyat": 1100, "rakip_stok": 80},
}
