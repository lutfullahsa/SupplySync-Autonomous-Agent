from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import func, distinct
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_tenant
from app.models.domain import Tenant, ReconciliationLog, VendorProfile, SupplierDocument, MatchStatus
from app.schemas.erp import HumanDecisionRequest
from app.services.reconciler import ReconciliationEngine
from app.services.notifier import resolve_smtp_config, deliver_smtp_background
from app.agent.graph import enrich_log_with_agent
from app.core.i18n import t

router = APIRouter()

class DisputeEmailRequest(BaseModel):
    recipient_email: Optional[str] = None



@router.get("/kpis")
def get_kpis(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant)
):
    total_docs = db.query(func.count(distinct(SupplierDocument.document_number))).filter(
        SupplierDocument.tenant_id == tenant.id
    ).scalar() or 0

    auto_approved = db.query(func.count(ReconciliationLog.id)).filter(
        ReconciliationLog.tenant_id == tenant.id,
        ReconciliationLog.status.in_([MatchStatus.AUTO_APPROVED, MatchStatus.SHADOW_APPROVED])
    ).scalar() or 0

    requires_review = db.query(func.count(ReconciliationLog.id)).filter(
        ReconciliationLog.tenant_id == tenant.id,
        ReconciliationLog.status == MatchStatus.REQUIRES_REVIEW
    ).scalar() or 0

    prevented_leakage = db.query(func.coalesce(func.sum(func.abs(ReconciliationLog.net_amount_diff)), 0.0)).filter(
        ReconciliationLog.tenant_id == tenant.id,
        ReconciliationLog.status.in_([MatchStatus.REQUIRES_REVIEW, MatchStatus.REJECTED])
    ).scalar() or 0.0

    return {
        "total_documents": int(total_docs),
        "auto_approved": int(auto_approved),
        "requires_review": int(requires_review),
        "prevented_leakage": round(float(prevented_leakage), 2)
    }

@router.get("/documents")
def list_ingested_documents(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant)
):
    rows = db.query(distinct(SupplierDocument.document_number)).filter(
        SupplierDocument.tenant_id == tenant.id
    ).order_by(SupplierDocument.document_number.desc()).all()
    return [r[0] for r in rows]
@router.post("/run/{document_number}")
def run_reconciliation(
    document_number: str,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant)
):
    is_en = (tenant.preferred_lang or "TR").upper() == "EN"
    logs = ReconciliationEngine.run_for_document(db, tenant, document_number)
    if not logs:
        raise HTTPException(status_code=404, detail=t("doc_not_found", is_en, doc=document_number))

    results = []
    for log in logs:
        draft = enrich_log_with_agent(log, tenant)
        log.draft_action_message = draft
        results.append({
            "log_id": str(log.id),
            "document_number": log.document_number,
            "po_number": log.po_number,
            "sku": log.sku,
            "status": log.status.value,
            "assigned_role": log.assigned_role.value,
            "net_amount_diff": log.net_amount_diff,
            "iban_mismatch": log.iban_mismatch,
            "legal_dispute_days_left": log.legal_dispute_days_left,
            "reasoning": log.agent_reasoning,
            "draft_action_message": draft
        })
    db.commit()
    return {"document_number": document_number, "processed_lines": len(results), "results": results}

@router.get("/logs")
def list_reconciliation_logs(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant)
):
    subq = (
        db.query(
            SupplierDocument.document_number.label("doc_no"),
            func.max(SupplierDocument.supplier_tax_id).label("tax_id")
        )
        .filter(SupplierDocument.tenant_id == tenant.id)
        .group_by(SupplierDocument.document_number)
        .subquery()
    )

    query = (
        db.query(ReconciliationLog, VendorProfile.contact_email)
        .outerjoin(subq, ReconciliationLog.document_number == subq.c.doc_no)
        .outerjoin(
            VendorProfile,
            (VendorProfile.tenant_id == tenant.id) & (VendorProfile.tax_id == subq.c.tax_id)
        )
        .filter(ReconciliationLog.tenant_id == tenant.id)
    )

    if status:
        query = query.filter(ReconciliationLog.status == status)

    rows = query.order_by(ReconciliationLog.created_at.desc()).offset(skip).limit(limit).all()

    return [
        {
            "log_id": str(l.id),
            "document_number": l.document_number,
            "po_number": l.po_number,
            "sku": l.sku,
            "status": l.status.value,
            "assigned_role": l.assigned_role.value,
            "net_amount_diff": l.net_amount_diff,
            "iban_mismatch": l.iban_mismatch,
            "legal_dispute_days_left": l.legal_dispute_days_left,
            "reasoning": l.agent_reasoning,
            "draft_action_message": l.draft_action_message,
            "vendor_email": contact_email or ""
        }
        for l, contact_email in rows
    ]

@router.post("/logs/{log_id}/decide")
def decide_reconciliation_log(
    log_id: str,
    payload: HumanDecisionRequest,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant)
):
    is_en = (tenant.preferred_lang or "TR").upper() == "EN"
    log = db.query(ReconciliationLog).filter(
        ReconciliationLog.id == log_id,
        ReconciliationLog.tenant_id == tenant.id
    ).first()
    if not log:
        raise HTTPException(status_code=404, detail=t("log_not_found", is_en))

    action = payload.action.upper()
    if action == "APPROVE":
        log.status = MatchStatus.AUTO_APPROVED
    elif action == "REJECT":
        log.status = MatchStatus.REJECTED
    else:
        raise HTTPException(status_code=400, detail=t("invalid_action", is_en))

    if payload.reviewer_note:
        note_prefix = "Reviewer Note" if is_en else "Yönetici Notu"
        log.agent_reasoning = f"{log.agent_reasoning} | [{note_prefix}: {payload.reviewer_note}]"

    db.commit()
    return {"log_id": str(log.id), "new_status": log.status.value}

@router.post("/logs/{log_id}/send-email")
def send_log_dispute_email(
    log_id: str,
    payload: DisputeEmailRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant)
):
    is_en = (tenant.preferred_lang or "TR").upper() == "EN"
    log = db.query(ReconciliationLog).filter(
        ReconciliationLog.id == log_id,
        ReconciliationLog.tenant_id == tenant.id
    ).first()
    if not log:
        raise HTTPException(status_code=404, detail=t("log_not_found", is_en))
    if not log.draft_action_message:
        raise HTTPException(status_code=400, detail=t("draft_not_found", is_en))

    target_email = (payload.recipient_email or "").strip()
    if not target_email:
        doc = db.query(SupplierDocument).filter(
            SupplierDocument.tenant_id == tenant.id,
            SupplierDocument.document_number == log.document_number
        ).first()
        if doc:
            vendor = db.query(VendorProfile).filter(
                VendorProfile.tenant_id == tenant.id,
                VendorProfile.tax_id == doc.supplier_tax_id
            ).first()
            if vendor and vendor.contact_email:
                target_email = vendor.contact_email

    if not target_email:
        raise HTTPException(status_code=400, detail=t("vendor_email_missing", is_en))

    subject = (
        f"Reconciliation Discrepancy Notice - Doc: {log.document_number} / PO: {log.po_number}"
        if is_en else
        f"Mutabakat Uyuşmazlığı Hk. - Belge: {log.document_number} / PO: {log.po_number}"
    )

    rules = tenant.tolerance_rule
    host, port, user, password = resolve_smtp_config(
        smtp_host=rules.smtp_host if rules else None,
        smtp_port=rules.smtp_port if rules else 587,
        smtp_user=rules.smtp_user if rules else None,
        smtp_pass=rules.smtp_password if rules else None
    )

    if not host or not user or not password:
        return {
            "status": "simulated",
            "recipient": target_email,
            "subject": subject,
            "message": t("email_simulated", is_en)
        }

    background_tasks.add_task(
        deliver_smtp_background,
        target_email,
        subject,
        log.draft_action_message,
        host,
        port,
        user,
        password
    )
    return {
        "status": "queued",
        "recipient": target_email,
        "subject": subject,
        "message": t("email_queued", is_en, email=target_email)
    }

@router.get("/vendor-scorecard")
def get_vendor_scorecard(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant)
):
    rows = db.query(
        ReconciliationLog.po_number,
        func.count(ReconciliationLog.id).label("total_lines"),
        func.sum(func.abs(ReconciliationLog.net_amount_diff)).label("total_variance")
    ).filter(
        ReconciliationLog.tenant_id == tenant.id
    ).group_by(ReconciliationLog.po_number).all()

    return [
        {
            "po_number": r.po_number,
            "total_lines": int(r.total_lines),
            "total_variance": round(float(r.total_variance or 0.0), 2)
        }
        for r in rows
    ]
