"""
AnadoluAI - Orkestratör Modülü
Akıllı yönlendirici + ajan dispatch (LLM gerektirmez, kural tabanlı)
"""
import re
import time
import random
from database import (
    get_order_by_id, get_orders, get_inventory, get_products,
    get_members, get_sales_data, get_cooperative_matches,
    update_order_status_db, add_agent_log, add_notification,
    get_dashboard_stats
)
from config import SENTIMENT_KEYWORDS, WEATHER_DATA, COMPETITOR_DATA

# === RAG BİLGİ TABANI (Gömülü dokümanlar) ===
KNOWLEDGE_BASE = {
    "safran_saklama": "Safran, serin (15-20°C), kuru ve karanlık bir ortamda saklanmalıdır. Hava geçirmez cam kavanozlarda muhafaza edilmelidir. Doğrudan güneş ışığından korunmalıdır. Uygun koşullarda 2-3 yıl tazeliğini korur. Nem oranı %60'ın altında tutulmalıdır.",
    "safran_kalite": "Kaliteli safran koyu kırmızı renkte olmalı, sarı veya turuncu iplikçikler kalite düşüklüğüne işaret eder. ISO 3632 standardına göre Category I safran en yüksek kalitedir. Kokusu güçlü, tatlımsı ve hafif metalik olmalıdır.",
    "safran_kullanim": "Safran yemeklere renk, tat ve aroma katar. Pilavlarda, tatlılarda, çorbalarda kullanılır. Kullanmadan önce ılık suda veya sütte 15-20 dakika bekletilmelidir. 1 gram safran yaklaşık 150-200 porsiyon yemek için yeterlidir.",
    "zeytin_hasat": "Zeytinler kasım-ocak ayları arasında hasat edilir. Sofralık zeytinler yeşilken, yağlık zeytinler siyahlaştığında toplanır. Hasat sonrası 24 saat içinde işlenmelidir.",
    "zeytinyagi_saklama": "Zeytinyağı koyu renkli cam şişelerde, serin ve karanlık yerde saklanmalıdır. İdeal saklama sıcaklığı 14-18°C'dir. Açıldıktan sonra 6 ay içinde tüketilmelidir.",
    "bal_saklama": "Bal oda sıcaklığında, kuru ve karanlık ortamda saklanmalıdır. Kristalleşme doğal bir süreçtir ve kaliteyi bozmaz. Benmari usulü ısıtarak çözülebilir. Metal kaşık kullanılmamalıdır.",
    "gubre_kullanim": "NPK gübre toprağa ekim öncesi veya büyüme döneminde uygulanır. Toprak analizi yaptırılması önerilir. Aşırı gübre kullanımı bitkilere zarar verebilir. Organik gübre toprağın yapısını iyileştirir.",
    "organik_tarim": "Organik tarımda sentetik gübre ve ilaç kullanılmaz. Doğal gübreler, kompost ve biyolojik mücadele yöntemleri tercih edilir. Organik sertifika için en az 3 yıllık dönüşüm süreci gereklidir.",
    "sera_tarim": "Sera tarımında sıcaklık, nem ve havalandırma kontrolü kritiktir. Damla sulama sistemi su tasarrufu sağlar. Sera içi sıcaklık domatesler için 20-25°C, biberler için 22-28°C olmalıdır.",
    "tohum_secimi": "Sertifikalı tohum kullanımı verimi %30-40 artırabilir. Bölgenin iklim koşullarına uygun çeşitler seçilmelidir. Tohumlar serin, kuru ortamda saklanmalıdır.",
    "kooperatif_bilgi": "AnadoluAI Tarım Kooperatifi, 5 üyeli bir tarım kooperatifidir. Karabük, Muğla, Antalya, Kastamonu ve Konya'da faaliyet göstermektedir. Safran, zeytin, sebze, bal ve tahıl üretimi yapmaktadır.",
}


def classify_intent(message: str) -> dict:
    """Mesajı analiz edip niyet, duygu ve hedef ajanı belirler."""
    msg_lower = message.lower()
    
    result = {
        "rag_required": False,
        "sql_required": False,
        "rag_query": "",
        "sql_query_intent": "",
        "target_agents": [],
        "sentiment": "neutral",
        "urgency": "low",
        "requires_human_escalation": False,
        "original_message": message,
    }
    
    # Duygu analizi
    for sentiment, keywords in SENTIMENT_KEYWORDS.items():
        for kw in keywords:
            if kw in msg_lower:
                result["sentiment"] = sentiment
                if sentiment == "angry":
                    result["urgency"] = "critical"
                    result["requires_human_escalation"] = True
                elif sentiment == "negative":
                    result["urgency"] = "high"
                break
    
    # Sipariş sorgusu
    order_match = re.search(r'(\d+)\s*(?:nolu?|numaralı|no|#)', msg_lower) or re.search(r'(?:sipariş|order)\s*#?\s*(\d+)', msg_lower)
    if order_match or any(w in msg_lower for w in ["sipariş", "kargo", "teslimat", "teslim", "nerede"]):
        result["sql_required"] = True
        result["target_agents"].append("operation")
        if order_match:
            result["sql_query_intent"] = f"Sipariş #{order_match.group(1)} durumu"
        else:
            result["sql_query_intent"] = "Sipariş durum sorgusu"
    
    # Stok sorgusu
    if any(w in msg_lower for w in ["stok", "envanter", "kaç tane", "kaç adet", "miktar", "kaldı"]):
        result["sql_required"] = True
        result["target_agents"].append("operation")
        result["sql_query_intent"] = "Stok durum sorgusu"
    
    # Fiyat sorgusu
    if any(w in msg_lower for w in ["fiyat", "ücret", "maliyet", "kaç lira", "kaç tl", "ne kadar"]):
        result["sql_required"] = True
        result["target_agents"].append("operation")
        result["sql_query_intent"] = "Fiyat sorgusu"
    
    # Bilgi/RAG sorgusu
    rag_keywords = ["nasıl", "nedir", "ne zaman", "saklama", "kullanım", "tavsiye", "öneri",
                     "kalite", "organik", "gübre", "tohum", "hasat", "sera", "tarım", "bilgi"]
    if any(w in msg_lower for w in rag_keywords):
        result["rag_required"] = True
        result["target_agents"].append("communicator")
        result["rag_query"] = message
    
    # Analiz / Rapor
    if any(w in msg_lower for w in ["analiz", "rapor", "trend", "öngörü", "tahmin", "istatistik", "satış"]):
        result["target_agents"].append("supply_chain")
    
    # Tedarikçi / Mail
    if any(w in msg_lower for w in ["tedarikçi", "mail", "email", "sipariş ver", "tedarik"]):
        result["target_agents"].append("supply_chain")
    
    # Kooperatif İmece
    if any(w in msg_lower for w in ["kooperatif", "imece", "paylaş", "transfer", "fazla", "ihtiyaç", "eşleştir"]):
        result["target_agents"].append("supply_chain")
    
    # Varsayılan ajan
    if not result["target_agents"]:
        result["rag_required"] = True
        result["target_agents"] = ["communicator"]
        result["rag_query"] = message
    
    return result


def query_knowledge_base(query: str) -> str:
    """Basit anahtar kelime tabanlı bilgi tabanı sorgusu."""
    query_lower = query.lower()
    best_match = ""
    best_score = 0
    
    for key, content in KNOWLEDGE_BASE.items():
        score = 0
        key_words = key.replace("_", " ").split()
        for word in key_words:
            if word in query_lower:
                score += 2
        content_words = content.lower().split()
        query_words = query_lower.split()
        for qw in query_words:
            if len(qw) > 3 and qw in content.lower():
                score += 1
        if score > best_score:
            best_score = score
            best_match = content
    
    if best_score > 0:
        return best_match
    return "Bu konu hakkında bilgi tabanımızda detaylı bilgi bulunmamaktadır. Lütfen kooperatif yönetimine danışınız."


def process_message(message: str) -> dict:
    """Ana mesaj işleme fonksiyonu. Mesajı analiz eder, ajanları çalıştırır, yanıt üretir."""
    start_time = time.time()
    
    # 1. Niyet Analizi
    intent = classify_intent(message)
    
    add_agent_log(
        "Orkestratör", "Niyet Analizi", "router",
        message,
        str(intent),
        intent["sentiment"],
        int((time.time() - start_time) * 1000)
    )
    
    responses = []
    tools_used = []
    
    # 2. Communicator Agent (RAG)
    if "communicator" in intent["target_agents"] and intent["rag_required"]:
        rag_start = time.time()
        rag_result = query_knowledge_base(intent["rag_query"] or message)
        rag_duration = int((time.time() - rag_start) * 1000)
        
        add_agent_log(
            "İletişim Ajanı", "RAG Sorgusu", "query_vector_db",
            intent["rag_query"], rag_result, intent["sentiment"], rag_duration
        )
        responses.append(("📚 Bilgi", rag_result))
        tools_used.append("query_vector_db")
    
    # 3. Operation Agent (SQL)
    if "operation" in intent["target_agents"] and intent["sql_required"]:
        sql_start = time.time()
        sql_result = handle_sql_intent(intent, message)
        sql_duration = int((time.time() - sql_start) * 1000)
        
        add_agent_log(
            "Operasyon Ajanı", "SQL Sorgusu", "execute_sql",
            intent["sql_query_intent"], sql_result, intent["sentiment"], sql_duration
        )
        responses.append(("📋 Operasyon", sql_result))
        tools_used.append("execute_sql")
    
    # 4. Supply Chain Agent
    if "supply_chain" in intent["target_agents"]:
        sc_start = time.time()
        sc_result = handle_supply_chain(intent, message)
        sc_duration = int((time.time() - sc_start) * 1000)
        
        add_agent_log(
            "Strateji Ajanı", "Analiz", "analyze_data",
            message, sc_result, intent["sentiment"], sc_duration
        )
        responses.append(("📊 Strateji", sc_result))
        tools_used.append("analyze_data")
    
    # 5. Duygu Durumu Kontrolü - Acil Durum
    if intent["sentiment"] == "angry":
        add_notification("🚨 Sinirli müşteri tespit edildi! Mesaj: " + message[:100], "danger")
        add_agent_log(
            "Orkestratör", "Acil Durum Bayrağı", "flag_urgent",
            message, "Acil durum bayrağı kaldırıldı, admin bilgilendirildi", "angry", 50
        )
        responses.append(("⚠️ Acil", "Müşterinin duygu durumu olumsuz tespit edildi. İnsan temsilciye aktarım önerilir. Admin paneline acil uyarı gönderildi."))
    
    # 6. Hava Durumu Kontrolü (sipariş varsa)
    order_match = re.search(r'(\d+)', message)
    if order_match and intent["sql_required"]:
        order = get_order_by_id(int(order_match.group(1)))
        if order and order.get("shipping_city") in WEATHER_DATA:
            weather = WEATHER_DATA[order["shipping_city"]]
            if weather["risk"] in ["orta", "yüksek"]:
                weather_msg = f"🌧️ {order['shipping_city']}: {weather['durum']} ({weather['sicaklik']}°C) - Sevkiyat riski: {weather['risk']}"
                responses.append(("🌤️ Hava", weather_msg))
                if weather["risk"] == "yüksek":
                    add_notification(f"⛈️ Yüksek sevkiyat riski! Sipariş #{order_match.group(1)} - {order['shipping_city']}", "danger")
                    add_agent_log(
                        "Operasyon Ajanı", "Hava Durumu Kontrolü", "check_weather",
                        order["shipping_city"], weather_msg, "neutral", 80
                    )
    
    # Yanıt birleştirme
    total_duration = int((time.time() - start_time) * 1000)
    
    final_response = {
        "intent": intent,
        "responses": responses,
        "tools_used": tools_used,
        "duration_ms": total_duration,
        "combined_text": format_response(responses, intent),
    }
    
    return final_response


def handle_sql_intent(intent: dict, message: str) -> str:
    """SQL tabanlı sorguları işler."""
    msg_lower = message.lower()
    
    # Sipariş sorgusu
    order_match = re.search(r'(\d+)', message)
    if order_match:
        order_id = int(order_match.group(1))
        order = get_order_by_id(order_id)
        if order:
            return (
                f"📦 Sipariş #{order['id']}\n"
                f"  Müşteri: {order['customer_name']}\n"
                f"  Durum: {order['status']}\n"
                f"  Tutar: {order['total_amount']:,.2f} ₺\n"
                f"  Şehir: {order['shipping_city']}\n"
                f"  Tarih: {order['created_at']}\n"
                f"  Hava Riski: {order['weather_risk']}"
            )
        else:
            return f"❌ Sipariş #{order_id} bulunamadı."
    
    # Stok sorgusu
    if any(w in msg_lower for w in ["stok", "envanter"]):
        inventory = get_inventory()
        critical = [i for i in inventory if i["quantity"] < i["min_threshold"]]
        if critical:
            lines = ["⚠️ Kritik Stok Durumu:"]
            for item in critical[:5]:
                lines.append(f"  • {item['product_name']} ({item['member_name']}): {item['quantity']}/{item['min_threshold']} {item.get('category', '')}")
            return "\n".join(lines)
        return "✅ Tüm stok seviyeleri normal."
    
    # Fiyat sorgusu
    if any(w in msg_lower for w in ["fiyat", "ücret"]):
        products = get_products()
        lines = ["💰 Güncel Fiyat Listesi:"]
        for p in products[:8]:
            lines.append(f"  • {p['name']}: {p['current_price']:,.2f} ₺")
        return "\n".join(lines)
    
    # Genel sipariş listesi
    orders = get_orders(limit=5)
    lines = ["📋 Son 5 Sipariş:"]
    for o in orders:
        lines.append(f"  #{o['id']} | {o['customer_name']} | {o['status']} | {o['total_amount']:,.2f} ₺")
    return "\n".join(lines)


def handle_supply_chain(intent: dict, message: str) -> str:
    """Strateji ve analiz sorgularını işler."""
    msg_lower = message.lower()
    
    if any(w in msg_lower for w in ["kooperatif", "imece", "eşleştir", "paylaş"]):
        matches = get_cooperative_matches()
        if matches:
            lines = ["🤝 Kooperatif İmece Eşleştirmeleri:"]
            for m in matches:
                lines.append(f"  • {m['supplier_name']} ({m['supplier_city']}) → {m['requester_name']} ({m['requester_city']})")
                lines.append(f"    Ürün: {m['product_name']} | Miktar: {m['quantity']} | Durum: {m['status']}")
            return "\n".join(lines)
        return "Şu anda aktif eşleştirme önerisi bulunmuyor."
    
    if any(w in msg_lower for w in ["analiz", "rapor", "trend", "satış"]):
        stats = get_dashboard_stats()
        sales = get_sales_data(30)
        total_sales = sum(s["daily_total"] or 0 for s in sales)
        avg_daily = total_sales / max(len(sales), 1)
        
        return (
            f"📊 Son 30 Gün Analiz Raporu:\n"
            f"  Toplam Sipariş: {stats['total_orders']}\n"
            f"  Toplam Ciro: {stats['total_revenue']:,.2f} ₺\n"
            f"  Günlük Ortalama: {avg_daily:,.2f} ₺\n"
            f"  Aktif Sipariş: {stats['active_orders']}\n"
            f"  Kritik Stok: {stats['critical_stock']} ürün\n"
            f"  Acil Sipariş: {stats['urgent_orders']}"
        )
    
    if any(w in msg_lower for w in ["tedarikçi", "mail", "email"]):
        return (
            "📧 Tedarikçi Mail Taslağı:\n\n"
            "Konu: Stok Yenileme Talebi\n"
            "Sayın Tedarikçi,\n"
            "Kooperatifimizin mevcut stok durumu değerlendirilmiş olup, "
            "aşağıdaki ürünlerde yenileme ihtiyacı tespit edilmiştir.\n"
            "Fiyat teklifinizi bekliyoruz.\n\nSaygılarımızla,\nAnadoluAI Kooperatifi"
        )
    
    return "Strateji ajanı analiz yapıyor... Detaylı rapor için 'satış analizi' veya 'kooperatif imece' yazın."


def format_response(responses: list, intent: dict) -> str:
    """Tüm ajan yanıtlarını tek metin olarak birleştirir."""
    if not responses:
        return "Merhaba! Size nasıl yardımcı olabilirim? Sipariş durumu, stok bilgisi, ürün bilgileri veya kooperatif hizmetleri hakkında soru sorabilirsiniz."
    
    parts = []
    for label, text in responses:
        parts.append(f"{label}\n{text}")
    
    combined = "\n\n".join(parts)
    
    # Duygu durumuna göre ekstra mesaj
    if intent["sentiment"] == "angry":
        combined = "🙏 Yaşadığınız rahatsızlık için çok özür dileriz.\n\n" + combined + "\n\n⚡ Konunuz en kısa sürede çözüme kavuşturulacaktır. Bir yetkilimiz sizinle iletişime geçecek."
    elif intent["sentiment"] == "negative":
        combined = "Sorununuzu anlıyorum, hemen ilgileniyorum.\n\n" + combined
    elif intent["sentiment"] == "positive":
        combined += "\n\n😊 Bizi tercih ettiğiniz için teşekkür ederiz!"
    
    return combined
