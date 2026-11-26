from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage
from app.core.config import settings
from app.models.domain import ReconciliationLog, Tenant, MatchStatus

class AgentState(TypedDict):
    tenant_name: str
    preferred_lang: str
    document_number: str
    po_number: str
    sku: str
    status: str
    assigned_role: str
    qty_diff: float
    price_diff_percent: float
    net_amount_diff: float
    iban_mismatch: bool
    legal_days_left: int
    reasoning: str
    warehouse_note: Optional[str]
    draft_message: str

def analyze_discrepancy_node(state: AgentState) -> AgentState:
    if state["status"] != MatchStatus.REQUIRES_REVIEW.value:
        state["draft_message"] = ""
    return state
def generate_draft_node(state: AgentState) -> AgentState:
    if state["status"] != MatchStatus.REQUIRES_REVIEW.value:
        return state

    lang = state["preferred_lang"].upper()
    note_info = state["warehouse_note"] or ("Belirtilmedi" if lang == "TR" else "None")

    if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.startswith("sk-"):
        try:
            from langchain_openai import ChatOpenAI
            from pydantic import SecretStr
            llm = ChatOpenAI(model="gpt-4o-mini", api_key=SecretStr(settings.OPENAI_API_KEY), temperature=0.2)
            prompt = (
                f"Company: {state['tenant_name']} | Language: {lang}\n"
                f"Document: {state['document_number']} | PO: {state['po_number']} | SKU: {state['sku']}\n"
                f"Discrepancy: {state['reasoning']} | Warehouse Note: {note_info}\n"
                f"Net Variance: {state['net_amount_diff']} | Legal Days Left: {state['legal_days_left']}\n"
                f"Draft a concise supplier dispute email in {lang} and a 1-line summary for {state['assigned_role']}."
            )
            response = llm.invoke([
                SystemMessage(content="You are an autonomous enterprise supply chain reconciliation agent."),
                HumanMessage(content=prompt)
            ])
            state["draft_message"] = str(response.content)
            return state
        except Exception:
            pass

    if lang == "EN":
        state["draft_message"] = (
            f"[INTERNAL -> {state['assigned_role']} | Legal Deadline: {state['legal_days_left']} days left]\n"
            f"Subject: Discrepancy Notice - Doc: {state['document_number']} / PO: {state['po_number']}\n\n"
            f"Dear Supplier,\nDiscrepancy found for PO {state['po_number']} (SKU: {state['sku']}):\n"
            f"- Findings: {state['reasoning']}\n- Warehouse Note: {note_info}\n- Net Variance: {state['net_amount_diff']}\n\n"
            f"Please issue a revised invoice or credit note.\nBest regards,\n{state['tenant_name']}"
        )
    else:
        state["draft_message"] = (
            f"[İÇ YÖNLENDİRME -> {state['assigned_role']} | Yasal Süre: Son {state['legal_days_left']} gün]\n"
            f"Konu: Mutabakat Uyuşmazlığı Hk. - Belge: {state['document_number']} / Sipariş: {state['po_number']}\n\n"
            f"Sayın Yetkili,\n{state['po_number']} numaralı siparişimize (SKU: {state['sku']}) ait {state['document_number']} belgesinde fark tespit edilmiştir:\n"
            f"- Tespit: {state['reasoning']}\n- Depo Notu: {note_info}\n- Net Fark: {state['net_amount_diff']}\n\n"
            f"Belgenin revize edilmesini rica ederiz.\nSaygılarımızla,\n{state['tenant_name']}"
        )
    return state

def build_reconciliation_agent():
    workflow = StateGraph(AgentState)
    workflow.add_node("analyze", analyze_discrepancy_node)
    workflow.add_node("draft", generate_draft_node)
    workflow.set_entry_point("analyze")
    workflow.add_edge("analyze", "draft")
    workflow.add_edge("draft", END)
    return workflow.compile()

reconciliation_agent = build_reconciliation_agent()

def enrich_log_with_agent(log: ReconciliationLog, tenant: Tenant, warehouse_note: Optional[str] = None) -> str:
    initial_state: AgentState = {
        "tenant_name": tenant.company_name,
        "preferred_lang": tenant.preferred_lang,
        "document_number": log.document_number,
        "po_number": log.po_number,
        "sku": log.sku,
        "status": log.status.value,
        "assigned_role": log.assigned_role.value,
        "qty_diff": log.qty_diff,
        "price_diff_percent": log.price_diff_percent,
        "net_amount_diff": log.net_amount_diff,
        "iban_mismatch": log.iban_mismatch,
        "legal_days_left": log.legal_dispute_days_left or 0,
        "reasoning": log.agent_reasoning or "",
        "warehouse_note": warehouse_note,
        "draft_message": ""
    }
    result = reconciliation_agent.invoke(initial_state)
    return result["draft_message"]
