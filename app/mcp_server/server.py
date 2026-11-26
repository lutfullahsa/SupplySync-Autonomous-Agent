from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from mcp.server.fastmcp import FastMCP satırının sonuna # type: ignore[attr-defined]
from app.core.database import SessionLocal
from app.core.security import hash_api_key
from app.models.domain import Tenant, ReconciliationLog, MatchStatus, WarehouseReceipt
from app.schemas.erp import SupplierDocumentCreate
from app.services.ingestion import IngestionService
from app.services.reconciler import ReconciliationEngine
from app.agent.graph import enrich_log_with_agent

mcp = FastMCP("SupplySync-Autonomous-Agent")

def _authenticate_tenant(db, api_key: str) -> Tenant:
    hashed = hash_api_key(api_key)
    tenant = db.query(Tenant).filter(Tenant.api_key_hash == hashed).first()
    if not tenant:
        raise ValueError("Geçersiz Tenant API Anahtarı.")
    return tenant

@mcp.tool()
def check_reconciliation_status(api_key: str, status_filter: Optional[str] = None) -> list[dict]:
    """
    Şirketin 3-Way mutabakat kayıtlarını AI asistanı üzerinden sorgular.
    status_filter: REQUIRES_REVIEW, AUTO_APPROVED, SHADOW_APPROVED, AWAITING_RECEIPT veya None (Tümü)
    """
    db = SessionLocal()
    try:
        tenant = _authenticate_tenant(db, api_key)
        query = db.query(ReconciliationLog).filter(ReconciliationLog.tenant_id == tenant.id)
        if status_filter:
            query = query.filter(ReconciliationLog.status == status_filter)
        logs = query.order_by(ReconciliationLog.created_at.desc()).limit(20).all()
        return [
            {
                "log_id": str(l.id),
                "document_number": l.document_number,
                "po_number": l.po_number,
                "sku": l.sku,
                "status": l.status.value,
                "assigned_role": l.assigned_role.value,
                "net_amount_diff": l.net_amount_diff,
                "legal_dispute_days_left": l.legal_dispute_days_left,
                "reasoning": l.agent_reasoning,
                "draft_action_message": l.draft_action_message
            }
            for l in logs
        ]
    finally:
        db.close()
@mcp.tool()
def run_document_reconciliation(api_key: str, document_number: str) -> dict:
    """Belirli bir fatura veya irsaliye numarası için 3-Way mutabakatı ve LangGraph ajanını çalıştırır."""
    db = SessionLocal()
    try:
        tenant = _authenticate_tenant(db, api_key)
        logs = ReconciliationEngine.run_for_document(db, tenant, document_number)
        if not logs:
            return {"error": f"{document_number} numaralı belge bulunamadı."}

        results = []
        for log in logs:
            receipt = db.query(WarehouseReceipt).filter(
                WarehouseReceipt.tenant_id == tenant.id,
                WarehouseReceipt.po_number == log.po_number,
                WarehouseReceipt.sku == log.sku
            ).order_by(WarehouseReceipt.received_at.desc()).first()
            note = receipt.warehouse_note if receipt else None
            if log.status == MatchStatus.REQUIRES_REVIEW:
                log.draft_action_message = enrich_log_with_agent(log, tenant, warehouse_note=note)
            results.append({
                "log_id": str(log.id),
                "sku": log.sku,
                "status": log.status.value,
                "reasoning": log.agent_reasoning,
                "draft": log.draft_action_message
            })
        db.commit()
        return {"document_number": document_number, "results": results}
    finally:
        db.close()

@mcp.tool()
def decide_discrepancy_via_ai(api_key: str, log_id: str, action: str, note: Optional[str] = None) -> dict:
    """Uyuşmazlık kaydını AI asistanı üzerinden onaylar (APPROVE) veya reddeder (REJECT)."""
    db = SessionLocal()
    try:
        tenant = _authenticate_tenant(db, api_key)
        log = db.query(ReconciliationLog).filter(
            ReconciliationLog.id == UUID(log_id),
            ReconciliationLog.tenant_id == tenant.id
        ).first()
        if not log:
            return {"error": "Mutabakat kaydı bulunamadı."}

        act = action.upper()
        if act == "APPROVE":
            log.status = MatchStatus.AUTO_APPROVED
        elif act == "REJECT":
            log.status = MatchStatus.REJECTED
        else:
            return {"error": "Geçersiz aksiyon: APPROVE veya REJECT kullanın."}

        if note:
            log.agent_reasoning = f"{log.agent_reasoning} | [AI Asistan Kararı: {note}]"
        db.commit()
        return {"log_id": str(log.id), "new_status": log.status.value}
    finally:
        db.close()

@mcp.tool()
def ingest_invoice_via_ai(
    api_key: str,
    supplier_tax_id: str,
    document_number: str,
    po_number: str,
    sku: str,
    billed_qty: float,
    billed_unit_price: float,
    declared_total_amount: float,
    billed_vat_rate: float = 20.0
) -> dict:
    """AI asistanının PDF/e-postadan okuduğu fatura satırını doğrudan sisteme kaydetmesini sağlar."""
    db = SessionLocal()
    try:
        tenant = _authenticate_tenant(db, api_key)
        payload = SupplierDocumentCreate(
            supplier_tax_id=supplier_tax_id,
            document_number=document_number,
            po_number=po_number,
            sku=sku,
            billed_qty=billed_qty,
            billed_unit_price=billed_unit_price,
            billed_vat_rate=billed_vat_rate,
            declared_total_amount=declared_total_amount,
            issue_date=datetime.now(timezone.utc).replace(tzinfo=None)
        )
        doc = IngestionService.ingest_supplier_document(db, tenant.id, payload)
        return {"status": "ingested", "document_id": str(doc.id), "document_number": doc.document_number}
    finally:
        db.close()

if __name__ == "__main__":
    mcp.run()
