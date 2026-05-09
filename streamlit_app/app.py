"""
streamlit_app/app.py
====================
OmniAgent Admin Paneli - Streamlit

ÇALIŞTIRMA:
    streamlit run streamlit_app/app.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ── Sayfa Yapılandırması ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="OmniAgent - KOBİ Kontrol Paneli",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        font-size: 2rem; font-weight: bold;
        color: #1f77b4; margin-bottom: 0.5rem;
    }
    .metric-card {
        background: #f0f2f6; border-radius: 10px;
        padding: 1rem; text-align: center;
    }
    .critical-badge {
        background: #ff4b4b; color: white;
        padding: 2px 8px; border-radius: 12px; font-size: 0.8rem;
    }
    .ok-badge {
        background: #00cc88; color: white;
        padding: 2px 8px; border-radius: 12px; font-size: 0.8rem;
    }
    .chat-user { background:#e3f2fd; padding:8px 12px; border-radius:12px; margin:4px 0; }
    .chat-bot  { background:#f1f8e9; padding:8px 12px; border-radius:12px; margin:4px 0; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 OmniAgent")
    st.markdown("**KOBİ Otonom Ekosistem**")
    st.divider()
    page = st.selectbox("📍 Sayfa", [
        "🏠 Dashboard",
        "💬 Canlı Chat (Demo)",
        "📦 Stok Yönetimi",
        "🛒 Siparişler",
        "📊 Analiz & Tedarik",
        "📋 Sistem Logları"
    ])
    st.divider()
    st.markdown(f"🕐 {datetime.now().strftime('%d.%m.%Y %H:%M')}")


# ── Veri Yükleyiciler ─────────────────────────────────────────────────────────

@st.cache_resource
def load_orchestrator():
    """Orkestratörü bir kez yükle (önbellekle)."""
    from orchestrator import get_orchestrator
    return get_orchestrator()

def get_stock_df():
    from database.db_manager import get_all_stock
    data = get_all_stock()
    return pd.DataFrame(data) if data else pd.DataFrame()

def get_orders_df():
    from database.db_manager import get_all_orders
    data = get_all_orders()
    return pd.DataFrame(data) if data else pd.DataFrame()

def get_logs_df():
    from database.db_manager import get_logs
    data = get_logs(100)
    return pd.DataFrame(data) if data else pd.DataFrame()


# ══════════════════════════════════════════════════════════════════════════════
# SAYFA: Dashboard
# ══════════════════════════════════════════════════════════════════════════════
if page == "🏠 Dashboard":
    st.markdown('<div class="main-header">🤖 OmniAgent Dashboard</div>', unsafe_allow_html=True)
    st.markdown("KOBİ ve Kooperatifler için Uçtan Uca Otonom Ekosistem")
    st.divider()

    stock_df  = get_stock_df()
    orders_df = get_orders_df()

    # Metrikler
    col1, col2, col3, col4 = st.columns(4)

    total_orders   = len(orders_df) if not orders_df.empty else 0
    pending_orders = len(orders_df[orders_df["status"] == "hazırlanıyor"]) if not orders_df.empty else 0
    shipped_orders = len(orders_df[orders_df["status"] == "kargoda"])      if not orders_df.empty else 0

    critical_stock = 0
    if not stock_df.empty:
        critical_stock = len(stock_df[stock_df["quantity"] <= stock_df["threshold"]])

    col1.metric("📦 Toplam Sipariş",   total_orders)
    col2.metric("⏳ Hazırlanıyor",      pending_orders)
    col3.metric("🚚 Kargoda",           shipped_orders)
    col4.metric("⚠️ Kritik Stok",       critical_stock,
                delta=f"-{critical_stock} ürün" if critical_stock else None,
                delta_color="inverse")

    st.divider()
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📦 Stok Durumu")
        if not stock_df.empty:
            for _, row in stock_df.iterrows():
                is_critical = row["quantity"] <= row["threshold"]
                badge = '<span class="critical-badge">KRİTİK</span>' if is_critical else '<span class="ok-badge">OK</span>'
                pct   = min(100, int(row["quantity"] / max(row["threshold"] * 2, 1) * 100))
                st.markdown(
                    f"{badge} **{row['product_name']}**: {row['quantity']} {row['unit']}",
                    unsafe_allow_html=True
                )
                st.progress(pct / 100)

    with col_right:
        st.subheader("🛒 Son Siparişler")
        if not orders_df.empty:
            display_df = orders_df[["id","customer_name","product","quantity","status"]].head(8)
            display_df.columns = ["#", "Müşteri", "Ürün", "Adet", "Durum"]
            st.dataframe(display_df, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# SAYFA: Canlı Chat Demo
# ══════════════════════════════════════════════════════════════════════════════
elif page == "💬 Canlı Chat (Demo)":
    st.subheader("💬 OmniAgent ile Canlı Chat")
    st.info("""
    **Demo Senaryoları dene:**
    - "128 nolu siparişim nerede?"
    - "Safranı nasıl saklamalıyım?"
    - "128 nolu siparişim nerede? Bir de safranı nasıl saklamalıyım?"
    - "10 kg domates depoya eklendi"
    - "Stok durumu nedir?"
    """)

    # Chat geçmişini session state'de tut
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Geçmiş mesajları göster
    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-user">👤 <b>Sen:</b> {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-bot">🤖 <b>OmniAgent:</b> {msg["content"]}</div>', unsafe_allow_html=True)
            if msg.get("intents"):
                st.caption(f"Niyetler: {', '.join(msg['intents'])}")

    # Kullanıcı girişi
    col_input, col_btn = st.columns([5, 1])
    with col_input:
        user_input = st.text_input("Mesajınız:", placeholder="Bir şey yazın...", label_visibility="collapsed", key="chat_input")
    with col_btn:
        send_btn = st.button("Gönder 📤", use_container_width=True)

    if send_btn and user_input:
        # Kullanıcı mesajını ekle
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        # Orkestratöre gönder
        with st.spinner("🤔 OmniAgent düşünüyor..."):
            try:
                orchestrator = load_orchestrator()
                result = orchestrator.process(user_input)
                response = result["response"]
                intents  = result.get("intents", [])
            except Exception as e:
                response = f"Hata: {str(e)}"
                intents  = []

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": response,
            "intents": intents
        })
        st.rerun()

    if st.button("🗑️ Sohbeti Temizle"):
        st.session_state.chat_history = []
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# SAYFA: Stok Yönetimi
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📦 Stok Yönetimi":
    st.subheader("📦 Stok Yönetimi")

    stock_df = get_stock_df()

    # Kritik uyarılar
    if not stock_df.empty:
        critical = stock_df[stock_df["quantity"] <= stock_df["threshold"]]
        if not critical.empty:
            st.error(f"⚠️ {len(critical)} ürün kritik stok seviyesinde!")
            for _, row in critical.iterrows():
                st.warning(f"**{row['product_name']}**: {row['quantity']} {row['unit']} kaldı (eşik: {row['threshold']})")

    # Tam tablo
    if not stock_df.empty:
        display = stock_df[["product_id","product_name","category","quantity","unit","threshold","price"]].copy()
        display.columns = ["Ürün Kodu","Ürün","Kategori","Miktar","Birim","Kritik Eşik","Fiyat (TL)"]
        st.dataframe(display, use_container_width=True, hide_index=True)

    # Manuel stok güncelleme
    st.divider()
    st.subheader("✏️ Stok Güncelle")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        product_options = stock_df["product_id"].tolist() if not stock_df.empty else []
        selected_product = st.selectbox("Ürün", product_options)
    with col2:
        operation = st.selectbox("İşlem", ["add", "subtract", "set"],
                                 format_func=lambda x: {"add":"Ekle","subtract":"Çıkar","set":"Ayarla"}[x])
    with col3:
        qty = st.number_input("Miktar", min_value=1, value=10)
    with col4:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("✅ Güncelle", use_container_width=True):
            from database.db_manager import update_stock
            update_stock(selected_product, qty, operation)
            st.success(f"Stok güncellendi!")
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# SAYFA: Siparişler
# ══════════════════════════════════════════════════════════════════════════════
elif page == "🛒 Siparişler":
    st.subheader("🛒 Sipariş Yönetimi")

    status_filter = st.selectbox("Durum Filtresi", ["Tümü","hazırlanıyor","kargoda","teslim edildi","iptal"])

    orders_df = get_orders_df()
    if not orders_df.empty:
        if status_filter != "Tümü":
            orders_df = orders_df[orders_df["status"] == status_filter]

        display = orders_df[["id","customer_name","product","quantity","status","created_at"]].copy()
        display.columns = ["#","Müşteri","Ürün","Adet","Durum","Tarih"]
        st.dataframe(display, use_container_width=True, hide_index=True)

    # Durum güncelleme
    st.divider()
    st.subheader("✏️ Sipariş Durumunu Güncelle")
    col1, col2, col3 = st.columns(3)
    with col1:
        order_id = st.number_input("Sipariş #", min_value=1, value=128)
    with col2:
        new_status = st.selectbox("Yeni Durum", ["hazırlanıyor","kargoda","teslim edildi","iptal"])
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("✅ Güncelle", use_container_width=True):
            from database.db_manager import update_order_status
            update_order_status(order_id, new_status)
            st.success(f"#{order_id} güncellendi: {new_status}")
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# SAYFA: Analiz & Tedarik
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📊 Analiz & Tedarik":
    st.subheader("📊 Stratejik Analiz & Tedarik")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔍 Talep Tahmini & Analiz Yap", use_container_width=True):
            with st.spinner("Gemini analiz yapıyor..."):
                from agents.supply_chain_agent import analyze_demand_forecast
                analysis = analyze_demand_forecast()
            st.markdown("### 📈 Analiz Sonucu")
            st.write(analysis)

    with col2:
        if st.button("⚠️ Tedarik Riski Kontrol Et", use_container_width=True):
            from agents.supply_chain_agent import detect_supply_risk
            risks = detect_supply_risk()
            if risks:
                st.error(f"{len(risks)} tedarik riski tespit edildi!")
                for r in risks:
                    st.warning(
                        f"**{r['product']}** | Risk: {r['risk_level']} | "
                        f"Stok: {r['current_stock']} | Öneri: {r['recommendation']}"
                    )
            else:
                st.success("✅ Tedarik zincirinde kritik risk yok.")

    st.divider()
    st.subheader("📧 Tedarikçi E-posta Taslağı")
    col_p, col_q, col_u = st.columns(3)
    with col_p:
        product_input = st.text_input("Ürün adı", "Organik Bal")
    with col_q:
        qty_input = st.number_input("Miktar", min_value=1, value=50)
    with col_u:
        urgency_input = st.selectbox("Aciliyet", ["normal","acil","planlı"])

    if st.button("✉️ E-posta Taslağı Oluştur"):
        with st.spinner("Gemini e-posta yazıyor..."):
            from agents.supply_chain_agent import draft_supplier_email
            email = draft_supplier_email(product_input, qty_input, urgency_input)
        st.markdown("### 📬 E-posta Taslağı")
        st.text_area("", email, height=200)


# ══════════════════════════════════════════════════════════════════════════════
# SAYFA: Sistem Logları
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📋 Sistem Logları":
    st.subheader("📋 Sistem Logları")

    logs_df = get_logs_df()
    if not logs_df.empty:
        display = logs_df[["timestamp","agent_name","action","detail"]].copy()
        display.columns = ["Zaman","Ajan","Eylem","Detay"]
        st.dataframe(display, use_container_width=True, hide_index=True)
    else:
        st.info("Henüz log kaydı yok.")

    if st.button("🔄 Logları Yenile"):
        st.rerun()