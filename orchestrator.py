"""
orchestrator.py
===============
Ana Orkestratör - LangGraph ile Multi-Agent Yönetimi
Gelen mesajı analiz eder ve doğru ajana yönlendirir.
Birden fazla niyet varsa paralel işler ve yanıtları birleştirir.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from typing import TypedDict, Annotated, List
from langgraph.graph import StateGraph, END
from database.db_manager import log_action, initialize_database, seed_demo_data
from rag.rag_engine import load_documents_to_db
from utils.gemini_client import classify_intent


# ── State Tanımı ──────────────────────────────────────────────────────────────
class AgentState(TypedDict):
    """
    Grafikten geçen veri yapısı.
    Her node bu state'i okur ve günceller.
    """
    message: str              # Ham kullanıcı mesajı
    customer_name: str        # Müşteri adı (varsa)
    intent_data: dict         # Niyet analizi sonucu
    intents: List[str]        # Tespit edilen niyet listesi
    communicator_result: dict # Communicator Agent sonucu
    operation_result: dict    # Operation Agent sonucu
    supply_result: dict       # Supply Chain Agent sonucu
    final_response: str       # Kullanıcıya gönderilecek son yanıt
    error: str                # Hata mesajı (varsa)


# ── Node Fonksiyonları ────────────────────────────────────────────────────────

def intent_classifier_node(state: AgentState) -> AgentState:
    """
    1. Adım: Mesajı analiz et ve niyeti tespit et.
    Hangi ajana gideceğini burada belirliyoruz.
    """
    print(f"\n🔍 [Orkestratör] Niyet tespiti yapılıyor...")
    intent_data = classify_intent(state["message"])
    print(f"   Tespit edilen niyetler: {intent_data.get('intents', [])}")

    return {
        **state,
        "intent_data": intent_data,
        "intents": intent_data.get("intents", ["genel_konusma"])
    }


def communicator_node(state: AgentState) -> AgentState:
    """
    2a. Adım: Müşteri iletişimi ve bilgi sorgulama.
    Sipariş sorguları + RAG bilgi sorguları burada işlenir.
    """
    from agents.communicator_agent import process_customer_message
    print(f"\n💬 [Communicator Agent] Çalışıyor...")

    result = process_customer_message(
        message=state["message"],
        customer_name=state.get("customer_name")
    )

    return {**state, "communicator_result": result}


def operation_node(state: AgentState) -> AgentState:
    """
    2b. Adım: Stok ve sipariş güncelleme işlemleri.
    """
    from agents.operation_agent import process_stock_command, check_and_alert_critical_stock
    print(f"\n⚙️  [Operation Agent] Çalışıyor...")

    intent_data = state.get("intent_data", {})
    intents = state.get("intents", [])

    result = {}
    if "stok_guncelleme" in intents:
        result = process_stock_command(state["message"], intent_data)
    elif "stok_sorgulama" in intents:
        from agents.operation_agent import get_stock_summary
        result = {"message": get_stock_summary(), "success": True}
    else:
        # Proaktif kritik stok kontrolü
        alerts = check_and_alert_critical_stock()
        if alerts:
            result = {"alerts": alerts, "success": True}

    return {**state, "operation_result": result}


def supply_chain_node(state: AgentState) -> AgentState:
    """
    2c. Adım: Tedarik zinciri analizi (arka planda).
    Doğrudan müşteriye yanıt vermez, yöneticiye bildirir.
    """
    from agents.supply_chain_agent import detect_supply_risk
    print(f"\n📊 [Supply Chain Agent] Risk analizi yapılıyor...")

    risks = detect_supply_risk()
    result = {"risks": risks, "risk_count": len(risks)}

    return {**state, "supply_result": result}


def response_composer_node(state: AgentState) -> AgentState:
    """
    3. Adım: Tüm agent sonuçlarını birleştirip final yanıtı oluştur.
    """
    print(f"\n📝 [Orkestratör] Yanıt birleştiriliyor...")

    response_parts = []
    intents = state.get("intents", [])

    # Communicator yanıtı (müşteriye)
    comm_result = state.get("communicator_result", {})
    if comm_result and comm_result.get("response"):
        response_parts.append(comm_result["response"])

    # Operasyon yanıtı (stok/güncelleme sonuçları)
    op_result = state.get("operation_result", {})
    if op_result and op_result.get("message") and any(i in ["stok_guncelleme", "stok_sorgulama"] for i in (intents or [])):
        response_parts.append(op_result["message"])

    # Eğer hiç yanıt yoksa genel yanıt
    if not response_parts:
        response_parts.append("Mesajınızı aldım, size en kısa sürede yardımcı olacağım.")

    final = "\n\n".join(response_parts)

    log_action("Orchestrator", "yanit_tamamlandi", final[:100])
    return {**state, "final_response": final}


# ── Yönlendirme Fonksiyonu ────────────────────────────────────────────────────

def route_after_intent(state: AgentState) -> str:
    """
    Niyet tespitinden sonra hangi node'a gidileceğini belirler.
    LangGraph'ın conditional edge'i bu fonksiyonu kullanır.
    """
    intents = state.get("intents", [])

    # Stok veya sipariş güncelleme/sorgulama varsa operasyona git
    if any(i in ["stok_guncelleme", "siparis_guncelleme", "stok_sorgulama"] for i in (intents or [])):
        return "operation_then_compose"

    # Tedarik riski veya analiz gerekiyorsa
    if any(i in ["talep_analizi", "fiyat_analizi"] for i in (intents or [])):
        return "supply_chain_then_compose"

    # Bilgi sorgulama veya genel konuşma
    if any(i in ["bilgi_sorgulama", "genel_konusma"] for i in (intents or [])):
         return "communicator_then_compose"

    return "communicator_then_compose"


# ── Graph Oluşturma ────────────────────────────────────────────────────────────

def build_graph():
    """LangGraph grafiğini oluşturur ve derler."""
    graph = StateGraph(AgentState)

    # Node'ları ekle
    graph.add_node("intent_classifier", intent_classifier_node)
    graph.add_node("communicator",      communicator_node)
    graph.add_node("operation",         operation_node)
    graph.add_node("supply_chain",      supply_chain_node)
    graph.add_node("response_composer", response_composer_node)

    # Başlangıç noktası
    graph.set_entry_point("intent_classifier")

    # Intent'ten sonra koşullu yönlendirme
    graph.add_conditional_edges(
        "intent_classifier",
        route_after_intent,
        {
            "communicator_then_compose": "communicator",
            "operation_then_compose":    "operation",
            "supply_chain_then_compose": "supply_chain"
        }
    )

    # Her agent'tan sonra response composer'a git
    graph.add_edge("communicator", "response_composer")
    graph.add_edge("operation",    "response_composer")
    graph.add_edge("supply_chain", "response_composer")
    graph.add_edge("response_composer", END)

    return graph.compile()


# ── Ana Orkestratör Sınıfı ────────────────────────────────────────────────────

class OmniAgentOrchestrator:
    """
    Tüm sistemi yöneten ana sınıf.
    Flask webhook ve Streamlit bu sınıfı kullanır.
    """

    def __init__(self):
        print("🚀 OmniAgent başlatılıyor...")
        # Veritabanı ve RAG başlat
        initialize_database()
        seed_demo_data()
        load_documents_to_db()
        # Grafiği derle
        self.graph = build_graph()
        print("✅ OmniAgent hazır!")

    def process(self, message: str, customer_name: str = None) -> dict:
        """
        Ana işlem fonksiyonu.
        Dış dünya (Flask, Streamlit) bu metodu çağırır.
        """
        initial_state = AgentState(
            message=message,
            customer_name=customer_name or "",
            intent_data={},
            intents=[],
            communicator_result={},
            operation_result={},
            supply_result={},
            final_response="",
            error=""
        )

        try:
            result = self.graph.invoke(initial_state)
            return {
                "response":    result["final_response"],
                "intents":     result["intents"],
                "intent_data": result["intent_data"],
                "success":     True
            }
        except Exception as e:
            log_action("Orchestrator", "hata", str(e))
            return {
                "response": "Sistemde bir hata oluştu, lütfen tekrar deneyin.",
                "success": False,
                "error": str(e)
            }


# Singleton instance (tüm modüller bunu import eder)
_orchestrator_instance = None

def get_orchestrator() -> OmniAgentOrchestrator:
    """Singleton pattern - orchestrator'ı tek seferde oluştur."""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = OmniAgentOrchestrator()
    return _orchestrator_instance


# ── Script olarak çalıştırılırsa ──────────────────────────────────────────────
if __name__ == "__main__":
    orchestrator = get_orchestrator()

    test_messages = [
        "Merhaba",
        "128 nolu siparişim ne zaman gelecek?",
        "Safranı nasıl saklamalıyım?",
        "128 nolu siparişim nerede? Bir de safranı nasıl saklamalıyım?",
        "10 kg domates depoya eklendi"
    ]

    print("\n" + "="*60)
    for msg in test_messages:
        print(f"\n👤 Kullanıcı: {msg}")
        result = orchestrator.process(msg)
        print(f"🤖 OmniAgent: {result['response']}")
        print(f"   Niyetler: {result['intents']}")
        print("-" * 40)