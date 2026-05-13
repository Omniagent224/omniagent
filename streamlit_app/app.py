"""AnadoluAI - Streamlit Ana Uygulama"""
import sys
import os

# Ana dizini (omniagent-Kaan) Python yoluna ekler
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Şimdi import yapabilirsiniz
from database import database as db
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from database import database as db
from orchestrator import process_message
from streamlit_app.config import WEATHER_DATA, COMPETITOR_DATA


# Sayfa ayarları
st.set_page_config(page_title="AnadoluAI", page_icon="🌾", layout="wide", initial_sidebar_state="expanded")

# Veritabanı başlat
db.init_database()
db.seed_database()

# Session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

# === CSS ===
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
:root { --bg-primary: #0f1117; --bg-card: rgba(30,34,50,0.85); --accent: #6c63ff; --accent2: #00d2ff; --danger: #ff4757; --success: #2ed573; --warning: #ffa502; --text: #e8e8e8; }
.stApp { font-family: 'Inter', sans-serif; }
div[data-testid="stSidebar"] { background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); }
div[data-testid="stSidebar"] .stMarkdown h1, div[data-testid="stSidebar"] .stMarkdown h2, div[data-testid="stSidebar"] .stMarkdown h3 { color: #e8e8e8; }
.metric-card { background: linear-gradient(135deg, rgba(108,99,255,0.15), rgba(0,210,255,0.1)); border: 1px solid rgba(108,99,255,0.3); border-radius: 16px; padding: 20px; backdrop-filter: blur(10px); transition: transform 0.3s; }
.metric-card:hover { transform: translateY(-2px); }
.metric-value { font-size: 2rem; font-weight: 700; background: linear-gradient(90deg, #6c63ff, #00d2ff); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.metric-label { font-size: 0.85rem; color: #888; margin-top: 4px; }
.alert-danger { background: rgba(255,71,87,0.15); border-left: 4px solid #ff4757; padding: 12px 16px; border-radius: 8px; margin: 8px 0; }
.alert-warning { background: rgba(255,165,2,0.15); border-left: 4px solid #ffa502; padding: 12px 16px; border-radius: 8px; margin: 8px 0; }
.alert-success { background: rgba(46,213,115,0.15); border-left: 4px solid #2ed573; padding: 12px 16px; border-radius: 8px; margin: 8px 0; }
.alert-info { background: rgba(108,99,255,0.15); border-left: 4px solid #6c63ff; padding: 12px 16px; border-radius: 8px; margin: 8px 0; }
.chat-user { background: linear-gradient(135deg, #6c63ff, #5a52d5); color: white; padding: 12px 16px; border-radius: 16px 16px 4px 16px; margin: 8px 0; max-width: 80%; margin-left: auto; }
.chat-bot { background: rgba(40,44,60,0.9); border: 1px solid rgba(108,99,255,0.2); color: #e8e8e8; padding: 12px 16px; border-radius: 16px 16px 16px 4px; margin: 8px 0; max-width: 85%; }
.agent-badge { display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; font-weight: 600; margin: 2px; }
.badge-orchestrator { background: rgba(108,99,255,0.3); color: #a29bfe; }
.badge-communicator { background: rgba(0,210,255,0.3); color: #74b9ff; }
.badge-operation { background: rgba(255,165,2,0.3); color: #ffeaa7; }
.badge-strategy { background: rgba(46,213,115,0.3); color: #55efc4; }
.badge-angry { background: rgba(255,71,87,0.3); color: #ff6b81; }
.status-badge { padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 500; }
.logo-text { font-size: 1.8rem; font-weight: 700; background: linear-gradient(90deg, #6c63ff, #00d2ff, #2ed573); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
</style>""", unsafe_allow_html=True)

# === SIDEBAR ===
with st.sidebar:
    st.markdown('<p class="logo-text">🌾 AnadoluAI</p>', unsafe_allow_html=True)
    st.caption("Akıllı Tarım Kooperatifi Yönetim Sistemi")
    st.divider()
    
    page = st.radio("📍 Navigasyon", ["Dashboard", "💬 Sohbet", "📦 Siparişler", "📊 Stok", "📊 Analiz & Tedarik", "🤖 Ajan Logları", "🤝 Kooperatif İmece"], label_visibility="collapsed")

    st.divider()
    stats = db.get_dashboard_stats()
    
    # Ajan durumları
    st.markdown("### 🤖 Ajan Durumu")
    st.markdown('<span class="agent-badge badge-orchestrator">● Orkestratör</span>', unsafe_allow_html=True)
    st.markdown('<span class="agent-badge badge-communicator">● İletişim Ajanı</span>', unsafe_allow_html=True)
    st.markdown('<span class="agent-badge badge-operation">● Operasyon Ajanı</span>', unsafe_allow_html=True)
    st.markdown('<span class="agent-badge badge-strategy">● Strateji Ajanı</span>', unsafe_allow_html=True)
    
    if stats["urgent_orders"] > 0:
        st.markdown(f'<div class="alert-danger">🚨 {stats["urgent_orders"]} Acil Sipariş!</div>', unsafe_allow_html=True)
    if stats["critical_stock"] > 0:
        st.markdown(f'<div class="alert-warning">⚠️ {stats["critical_stock"]} Kritik Stok</div>', unsafe_allow_html=True)


# === DASHBOARD ===
if page == "Dashboard":
    st.markdown("## 📊 Kontrol Paneli")
    
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["total_orders"]}</div><div class="metric-label">Toplam Sipariş</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["total_revenue"]:,.0f} ₺</div><div class="metric-label">Toplam Ciro</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["active_orders"]}</div><div class="metric-label">Aktif Sipariş</div></div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["member_count"]}</div><div class="metric-label">Kooperatif Üyesi</div></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    col_left, col_right = st.columns([3, 2])
    
    with col_left:
        st.markdown("### 📈 Son 30 Gün Satış Trendi")
        sales = db.get_sales_data(30)
        if sales:
            df_sales = pd.DataFrame(sales)
            fig = px.area(df_sales, x="date", y="daily_total", labels={"date": "Tarih", "daily_total": "Ciro (₺)"}, color_discrete_sequence=["#6c63ff"])
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300, margin=dict(l=20,r=20,t=10,b=20))
            st.plotly_chart(fig, use_container_width=True)
    
    with col_right:
        st.markdown("### 📦 Sipariş Durumları")
        status_counts = db.get_order_status_counts()
        if status_counts:
            colors = {"Yeni": "#6c63ff", "Onay Bekliyor": "#ffa502", "Hazırlanıyor": "#00d2ff", "Kargoda": "#2ed573", "Teslim Edildi": "#a4b0be", "İptal Edildi": "#ff4757"}
            fig2 = go.Figure(data=[go.Pie(labels=list(status_counts.keys()), values=list(status_counts.values()), hole=0.5, marker_colors=[colors.get(s, "#888") for s in status_counts.keys()])])
            fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=300, margin=dict(l=20,r=20,t=10,b=20), showlegend=True)
            st.plotly_chart(fig2, use_container_width=True)
    
    # Bildirimler ve son ajan logları
    col_n, col_a = st.columns(2)
    with col_n:
        st.markdown("### 🔔 Son Bildirimler")
        notifs = db.get_notifications()
        for n in notifs[:5]:
            css_class = f"alert-{n['notification_type']}"
            st.markdown(f'<div class="{css_class}">{n["message"]}</div>', unsafe_allow_html=True)
    
    with col_a:
        st.markdown("### 🤖 Son Ajan Aktiviteleri")
        logs = db.get_agent_logs(5)
        for log in logs:
            badge_map = {"Orkestratör": "orchestrator", "İletişim Ajanı": "communicator", "Operasyon Ajanı": "operation", "Strateji Ajanı": "strategy"}
            badge = badge_map.get(log["agent_name"], "orchestrator")
            st.markdown(f'<span class="agent-badge badge-{badge}">{log["agent_name"]}</span> {log["action"]} <small>({log["duration_ms"]}ms)</small>', unsafe_allow_html=True)
            if log.get("output_data"):
                st.caption(log["output_data"][:120] + "..." if len(str(log["output_data"])) > 120 else log["output_data"])


# === SOHBET ===
elif page == "💬 Sohbet":
    st.markdown("## 💬 WhatsApp Simülatörü")
    st.caption("Müşteri mesajlarını simüle edin - Orkestratör otomatik yönlendirir")
    
    col_chat, col_log = st.columns([3, 2])
    
    with col_chat:
        # Hazır mesajlar
        st.markdown("**🚀 Hızlı Mesajlar:**")
        quick_cols = st.columns(3)
        quick_msgs = ["128 nolu siparişim nerede?", "Safran nasıl saklanır?", "Stok durumu nedir?", "Kargom nerede kaldı rezalet!", "Satış analizi raporu", "Kooperatif imece eşleştirme"]
        for i, msg in enumerate(quick_msgs):
            with quick_cols[i % 3]:
                if st.button(msg, key=f"q_{i}", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": msg})
                    result = process_message(msg)
                    st.session_state.messages.append({"role": "assistant", "content": result["combined_text"], "meta": result})
                    st.rerun()
        
        st.divider()
        
        # Mesaj geçmişi
        chat_container = st.container(height=400)
        with chat_container:
            if not st.session_state.messages:
                st.markdown('<div class="chat-bot">Merhaba! 🌾 Ben AnadoluAI asistanınız. Sipariş takibi, stok bilgisi, ürün danışmanlığı ve kooperatif hizmetleri konusunda size yardımcı olabilirim.</div>', unsafe_allow_html=True)
            for msg in st.session_state.messages:
                if msg["role"] == "user":
                    st.markdown(f'<div class="chat-user">{msg["content"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="chat-bot">{msg["content"]}</div>', unsafe_allow_html=True)
        
        # Mesaj girişi
        user_input = st.chat_input("Mesajınızı yazın...")
        if user_input:
            st.session_state.messages.append({"role": "user", "content": user_input})
            result = process_message(user_input)
            st.session_state.messages.append({"role": "assistant", "content": result["combined_text"], "meta": result})
            st.rerun()
    
    with col_log:
        st.markdown("### 🧠 Ajan Düşünce Zinciri")
        logs = db.get_agent_logs(8)
        for log in logs:
            badge_map = {"Orkestratör": "orchestrator", "İletişim Ajanı": "communicator", "Operasyon Ajanı": "operation", "Strateji Ajanı": "strategy"}
            badge = badge_map.get(log["agent_name"], "orchestrator")
            sentiment_icon = {"angry": "😡", "negative": "😟", "neutral": "😐", "positive": "😊"}.get(log.get("sentiment", ""), "")
            
            with st.expander(f"{log['agent_name']} → {log['action']} {sentiment_icon}", expanded=False):
                st.code(f"Tool: {log['tool_used']}\nGirdi: {log['input_data']}\nÇıktı: {log['output_data']}\nSüre: {log['duration_ms']}ms")


# === SİPARİŞLER ===
elif page == "📦 Siparişler":
    st.markdown("## 📦 Sipariş Yönetimi")
    
    filter_col1, filter_col2 = st.columns([1, 3])
    with filter_col1:
        status_filter = st.selectbox("Durum Filtresi", ["Tümü", "Yeni", "Onay Bekliyor", "Hazırlanıyor", "Kargoda", "Teslim Edildi", "İptal Edildi"])
    
    orders = db.get_orders(status=None if status_filter == "Tümü" else status_filter, limit=30)
    
    if orders:
        df = pd.DataFrame(orders)
        display_cols = ["id", "customer_name", "status", "total_amount", "shipping_city", "weather_risk", "urgent_flag", "created_at"]
        available = [c for c in display_cols if c in df.columns]
        df_display = df[available].copy()
        df_display.columns = ["#", "Müşteri", "Durum", "Tutar (₺)", "Şehir", "Hava Riski", "Acil", "Tarih"][:len(available)]
        
        st.dataframe(df_display, use_container_width=True, height=400, column_config={
            "Tutar (₺)": st.column_config.NumberColumn(format="%.2f ₺"),
            "Acil": st.column_config.CheckboxColumn(),
        })
        
        # Durum güncelleme
        st.markdown("### ✏️ Sipariş Durumu Güncelle")
        uc1, uc2, uc3 = st.columns(3)
        with uc1:
            order_id = st.number_input("Sipariş No", min_value=1, value=1)
        with uc2:
            new_status = st.selectbox("Yeni Durum", ["Onay Bekliyor", "Hazırlanıyor", "Kargoda", "Teslim Edildi", "İptal Edildi"])
        with uc3:
            st.write("")
            st.write("")
            if st.button("✅ Güncelle", type="primary"):
                db.update_order_status_db(order_id, new_status)
                db.add_agent_log("Operasyon Ajanı", "Durum Güncelleme", "update_order_status", f"Sipariş #{order_id}", f"Durum → {new_status}", "neutral", 50)
                st.success(f"Sipariş #{order_id} durumu '{new_status}' olarak güncellendi!")
                st.rerun()


# === STOK ===
elif page == "📊 Stok":
    st.markdown("## 📊 Stok & Fiyat Yönetimi")
    
    tab1, tab2, tab3 = st.tabs(["📦 Stok Durumu", "💰 Rakip Fiyatlar", "📈 Fiyat Geçmişi"])
    
    with tab1:
        inventory = db.get_inventory()
        if inventory:
            df_inv = pd.DataFrame(inventory)
            
            # Kritik stok uyarıları
            critical = [i for i in inventory if i["quantity"] < i["min_threshold"]]
            if critical:
                st.markdown(f'<div class="alert-danger">⚠️ {len(critical)} üründe kritik stok seviyesi!</div>', unsafe_allow_html=True)
                for c in critical:
                    st.markdown(f'<div class="alert-warning">📦 {c["product_name"]} ({c["member_name"]}): {c["quantity"]:.0f}/{c["min_threshold"]:.0f}</div>', unsafe_allow_html=True)
            
            # Stok grafiği
            fig = go.Figure()
            for item in inventory:
                color = "#ff4757" if item["quantity"] < item["min_threshold"] else "#2ed573" if item["quantity"] > item["min_threshold"] * 2 else "#ffa502"
                fig.add_trace(go.Bar(name=item["member_name"], x=[item["product_name"]], y=[item["quantity"]], marker_color=color, showlegend=False))
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=350, margin=dict(l=20,r=20,t=10,b=60), xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.markdown("### 🏪 Rakip Fiyat Karşılaştırma")
        products = db.get_products()
        for p in products:
            if p["name"] in COMPETITOR_DATA:
                comp = COMPETITOR_DATA[p["name"]]
                diff = ((p["current_price"] - comp["rakip_fiyat"]) / comp["rakip_fiyat"]) * 100
                
                rc1, rc2, rc3, rc4 = st.columns([3, 2, 2, 2])
                with rc1:
                    st.write(f"**{p['name']}**")
                with rc2:
                    st.write(f"Bizim: **{p['current_price']:,.0f} ₺**")
                with rc3:
                    st.write(f"Rakip: **{comp['rakip_fiyat']:,.0f} ₺**")
                with rc4:
                    if comp["rakip_stok"] == 0:
                        if st.button(f"📈 %5 Artır", key=f"price_{p['id']}"):
                            st.success(f"Fiyat artış önerisi gönderildi!")
                            db.add_notification(f"💰 {p['name']} fiyat artışı onaylandı (+%5)", "success")
                    else:
                        st.write(f"Rakip stok: {comp['rakip_stok']}")
                st.divider()
    
    with tab3:
        st.markdown("### 📈 Fiyat Değişim Geçmişi")
        conn = db.get_connection()
        ph = conn.execute("SELECT ph.*, p.name as product_name FROM price_history ph JOIN products p ON ph.product_id=p.id ORDER BY ph.changed_at DESC LIMIT 30").fetchall()
        conn.close()
        if ph:
            df_ph = pd.DataFrame([dict(r) for r in ph])
            fig = px.line(df_ph, x="changed_at", y="new_price", color="product_name", labels={"changed_at": "Tarih", "new_price": "Fiyat (₺)", "product_name": "Ürün"})
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=400)
            st.plotly_chart(fig, use_container_width=True)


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


# === AJAN LOGLARI ===
elif page == "🤖 Ajan Logları":
    st.markdown("## 🤖 Ajan Aktivite Logları")
    
    logs = db.get_agent_logs(30)
    
    if logs:
        # Özet metrikler
        m1, m2, m3, m4 = st.columns(4)
        agent_counts = {}
        for l in logs:
            agent_counts[l["agent_name"]] = agent_counts.get(l["agent_name"], 0) + 1
        total_time = sum(l["duration_ms"] or 0 for l in logs)
        
        with m1:
            st.metric("Toplam İşlem", len(logs))
        with m2:
            st.metric("Toplam Süre", f"{total_time}ms")
        with m3:
            angry_count = sum(1 for l in logs if l.get("sentiment") == "angry")
            st.metric("Acil Durum", angry_count)
        with m4:
            st.metric("Ort. Süre", f"{total_time // max(len(logs),1)}ms")
        
        st.divider()
        
        # Timeline
        for log in logs:
            badge_map = {"Orkestratör": "orchestrator", "İletişim Ajanı": "communicator", "Operasyon Ajanı": "operation", "Strateji Ajanı": "strategy"}
            badge = badge_map.get(log["agent_name"], "orchestrator")
            sentiment_icon = {"angry": "😡", "negative": "😟", "neutral": "😐", "positive": "😊"}.get(log.get("sentiment", ""), "😐")
            
            with st.expander(f'{sentiment_icon} **{log["agent_name"]}** → {log["action"]} | 🔧 {log["tool_used"]} | ⏱️ {log["duration_ms"]}ms'):
                st.markdown(f'<span class="agent-badge badge-{badge}">{log["agent_name"]}</span>', unsafe_allow_html=True)
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**📥 Girdi:**")
                    st.code(log["input_data"] or "-")
                with col2:
                    st.markdown("**📤 Çıktı:**")
                    st.code(log["output_data"] or "-")


# === KOOPERATİF İMECE ===
elif page == "🤝 Kooperatif İmece":
    st.markdown("## 🤝 Kooperatif İçi Kaynak Paylaşımı")
    st.caption("Üyeler arasında fazla/eksik stok eşleştirmesi")
    
    # Üye kartları
    members = db.get_members()
    mcols = st.columns(len(members))
    for i, m in enumerate(members):
        with mcols[i]:
            st.markdown(f"""<div class="metric-card">
                <div style="font-size:1.5rem">👨‍🌾</div>
                <div style="font-weight:600">{m['name']}</div>
                <div style="font-size:0.8rem;color:#888">{m['city']}</div>
                <div style="font-size:0.75rem;color:#6c63ff">{m['specialty']}</div>
            </div>""", unsafe_allow_html=True)
    
    st.divider()
    
    # Stok matrisi - fazla/eksik
    st.markdown("### 📊 Stok Durum Matrisi")
    inventory = db.get_inventory()
    critical = [i for i in inventory if i["quantity"] < i["min_threshold"]]
    surplus = [i for i in inventory if i["quantity"] > i["min_threshold"] * 3]
    
    col_need, col_have = st.columns(2)
    with col_need:
        st.markdown("#### ❌ İhtiyaç (Kritik Stok)")
        for c in critical:
            st.markdown(f'<div class="alert-danger">📦 **{c["member_name"]}** → {c["product_name"]}: {c["quantity"]:.0f}/{c["min_threshold"]:.0f}</div>', unsafe_allow_html=True)
    
    with col_have:
        st.markdown("#### ✅ Fazla Stok")
        for s in surplus:
            st.markdown(f'<div class="alert-success">📦 **{s["member_name"]}** → {s["product_name"]}: {s["quantity"]:.0f} (min: {s["min_threshold"]:.0f})</div>', unsafe_allow_html=True)
    
    st.divider()
    
    # Eşleştirmeler
    st.markdown("### 🔄 Otomatik Eşleştirme Önerileri")
    matches = db.get_cooperative_matches()
    for m in matches:
        st.markdown(f"""<div class="alert-info">
            🤝 <b>{m['supplier_name']}</b> ({m['supplier_city']}) → <b>{m['requester_name']}</b> ({m['requester_city']})<br>
            📦 {m['product_name']} | Miktar: {m['quantity']} | Durum: {m['status']}<br>
            <small>{m['message']}</small>
        </div>""", unsafe_allow_html=True)
    
    # Hava durumu
    st.divider()
    st.markdown("### 🌤️ Bölgesel Hava Durumu (Sevkiyat Riski)")
    wcols = st.columns(len(WEATHER_DATA))
    weather_icons = {"Güneşli": "☀️", "Yağmurlu": "🌧️", "Fırtınalı": "⛈️", "Parçalı Bulutlu": "⛅"}
    for i, (city, data) in enumerate(WEATHER_DATA.items()):
        with wcols[i % len(wcols)]:
            icon = weather_icons.get(data["durum"], "🌡️")
            risk_color = {"düşük": "success", "orta": "warning", "yüksek": "danger"}[data["risk"]]
            st.markdown(f'<div class="alert-{risk_color}" style="text-align:center">{icon}<br><b>{city}</b><br>{data["sicaklik"]}°C<br>{data["durum"]}</div>', unsafe_allow_html=True)
