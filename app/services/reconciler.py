from datetime import datetime, timezone
from typing import List
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.domain import (
    Tenant, PurchaseOrder, POItem, WarehouseReceipt,
    SupplierDocument, VendorProfile, ProductAlias, ReconciliationLog,
    MatchStatus, ApprovalRole
)

class ReconciliationEngine:
    @staticmethod
    def run_for_document(db: Session, tenant: Tenant, document_number: str) -> List[ReconciliationLog]:
        docs = db.query(SupplierDocument).filter(
            SupplierDocument.tenant_id == tenant.id,
            SupplierDocument.document_number == document_number
        ).all()

        if not docs:
            return []
        db.query(ReconciliationLog).filter(
            ReconciliationLog.tenant_id == tenant.id,
            ReconciliationLog.document_number == document_number,
            ReconciliationLog.status.in_([MatchStatus.PENDING, MatchStatus.REQUIRES_REVIEW, MatchStatus.AWAITING_RECEIPT])
        ).delete(synchronize_session=False)


        is_en = (tenant.preferred_lang or "TR").upper() == "EN"
        rules = tenant.tolerance_rule
        qty_tol = rules.qty_tolerance_percent if rules else 2.0
        price_tol = rules.price_tolerance_percent if rules else 1.0
        max_auto_amt = rules.max_auto_approve_amount if rules else 5000.0
        max_freight = rules.max_freight_allowance if rules else 500.0
        wait_hours = rules.receipt_wait_hours if rules else 48
        shadow_mode = rules.shadow_mode if rules else True

        logs: List[ReconciliationLog] = []
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        for doc in docs:
            reasons: List[str] = []
            assigned_role = ApprovalRole.NONE
            status = MatchStatus.AUTO_APPROVED
            qty_diff = 0.0
            price_diff_pct = 0.0
            net_amount_diff = 0.0
            iban_mismatch = False

            issue_dt = doc.issue_date.replace(tzinfo=None) if doc.issue_date.tzinfo else doc.issue_date
            days_elapsed = max(0, (now - issue_dt).days)
            legal_days_left = max(0, 7 - days_elapsed)

            vendor = db.query(VendorProfile).filter(
                VendorProfile.tenant_id == tenant.id,
                VendorProfile.tax_id == doc.supplier_tax_id
            ).first()
            if vendor and vendor.verified_iban and doc.supplier_iban:
                if vendor.verified_iban.replace(" ", "").upper() != doc.supplier_iban.replace(" ", "").upper():
                    iban_mismatch = True
                    reasons.append(
                        f"CRITICAL FRAUD ALERT (BEC): Invoice IBAN ({doc.supplier_iban}) does not match verified vendor IBAN ({vendor.verified_iban})."
                        if is_en else
                        f"KRİTİK DOLANDIRICILIK UYARISI (BEC): Fatura IBAN'ı ({doc.supplier_iban}) kayıtlı onaylı IBAN ({vendor.verified_iban}) ile uyuşmuyor."
                    )

            alias = db.query(ProductAlias).filter(
                ProductAlias.tenant_id == tenant.id,
                ProductAlias.supplier_tax_id == doc.supplier_tax_id,
                ProductAlias.supplier_sku == doc.sku
            ).first()
            internal_sku = alias.internal_sku if alias else doc.sku
            uom_factor = alias.uom_conversion_factor if alias else 1.0
            effective_billed_qty = doc.billed_qty * uom_factor
            effective_unit_price = doc.billed_unit_price / uom_factor

            expected_net = round(doc.billed_qty * doc.billed_unit_price, 2)
            expected_gross = round(expected_net * (1 + doc.billed_vat_rate / 100.0), 2)
            if abs(expected_gross - doc.declared_total_amount) > 1.0:
                net_amount_diff += round(doc.declared_total_amount - expected_gross, 2)
                reasons.append(
                    f"Invoice math mismatch: calculated gross ({expected_gross}) differs from declared total ({doc.declared_total_amount})."
                    if is_en else
                    "Fatura kalem çarpımı ile beyan edilen genel toplam uyuşmuyor."
                )
            if doc.is_freight_line:
                if doc.declared_total_amount > max_freight:
                    net_amount_diff += round(doc.declared_total_amount - max_freight, 2)
                    reasons.append(
                        f"Non-PO freight/handling charge ({doc.declared_total_amount}) exceeds allowed limit ({max_freight})."
                        if is_en else
                        f"PO dışı navlun/ek masraf ({doc.declared_total_amount}) izin verilen limiti ({max_freight}) aşıyor."
                    )
            else:
                po = db.query(PurchaseOrder).filter(
                    PurchaseOrder.tenant_id == tenant.id,
                    PurchaseOrder.po_number == doc.po_number
                ).first()
                po_item = None
                if po:
                    po_item = db.query(POItem).filter(
                        POItem.po_id == po.id,
                        POItem.sku == internal_sku
                    ).first()

                if not po or not po_item:
                    reasons.append(
                        f"No matching Purchase Order ({doc.po_number}) or SKU ({internal_sku}) found."
                        if is_en else
                        f"Sistemde eşleşen Sipariş ({doc.po_number}) veya SKU ({internal_sku}) bulunamadı."
                    )
                else:
                    if abs(doc.billed_vat_rate - po_item.vat_rate) > 0.01:
                        reasons.append(
                            f"VAT rate mismatch: PO expected {po_item.vat_rate}%, Invoice billed {doc.billed_vat_rate}%."
                            if is_en else
                            f"KDV oranı uyuşmazlığı: Sipariş %{po_item.vat_rate}, Fatura %{doc.billed_vat_rate}."
                        )

                    if po_item.unit_price > 0:
                        price_diff_pct = round(((effective_unit_price - po_item.unit_price) / po_item.unit_price) * 100.0, 2)
                    if abs(price_diff_pct) > price_tol:
                        net_amount_diff += round((effective_unit_price - po_item.unit_price) * effective_billed_qty, 2)
                        reasons.append(
                            f"Unit price variance ({price_diff_pct}%): PO={po_item.unit_price}, Invoice={round(effective_unit_price, 2)}."
                            if is_en else
                            f"Birim fiyat farkı (%{price_diff_pct}): Sipariş={po_item.unit_price}, Fatura={round(effective_unit_price, 2)}."
                        )

                    
                    total_received, total_damaged = db.query(
                        func.coalesce(func.sum(WarehouseReceipt.received_qty), 0.0),
                        func.coalesce(func.sum(WarehouseReceipt.damaged_qty), 0.0)
                    ).filter(
                        WarehouseReceipt.tenant_id == tenant.id,
                        WarehouseReceipt.po_number == doc.po_number,
                        WarehouseReceipt.sku == internal_sku
                    ).one()
                    total_received = float(total_received)
                    total_damaged = float(total_damaged)

                    hours_since_issue = (now - issue_dt).total_seconds() / 3600.0
                    if total_received == 0.0 and total_damaged == 0.0 and hours_since_issue < wait_hours:
                        status = MatchStatus.AWAITING_RECEIPT
                        reasons.append(
                            f"Warehouse receipt not yet logged; held under {wait_hours}h grace period."
                            if is_en else
                            f"Depo mal kabul kaydı henüz düşmedi; {wait_hours} saatlik bekleme süresinde."
                        )
                    else:
                        qty_diff = round(effective_billed_qty - total_received, 2)
                        allowed_qty_diff = (effective_billed_qty * qty_tol) / 100.0
                        if abs(qty_diff) > allowed_qty_diff or total_damaged > 0:
                            net_amount_diff += round(qty_diff * po_item.unit_price, 2)
                            reasons.append(
                                f"Quantity/Damage mismatch: Billed={effective_billed_qty}, Accepted={total_received}, Damaged={total_damaged}."
                                if is_en else
                                f"Miktar/Hasar uyuşmazlığı: Faturalanan={effective_billed_qty}, Sağlam Depo Girişi={total_received}, Hasarlı={total_damaged}."
                            )

            if iban_mismatch or doc.declared_total_amount > max_auto_amt:
                if reasons or iban_mismatch or doc.declared_total_amount > max_auto_amt:
                    if doc.declared_total_amount > max_auto_amt and not reasons:
                        reasons.append(
                            f"Invoice total ({doc.declared_total_amount}) exceeds auto-approval ceiling ({max_auto_amt})."
                            if is_en else
                            f"Fatura tutarı ({doc.declared_total_amount}) otonom onay tavanını ({max_auto_amt}) aşıyor."
                        )
                    status = MatchStatus.REQUIRES_REVIEW
                    assigned_role = ApprovalRole.CFO
            elif status == MatchStatus.AWAITING_RECEIPT:
                assigned_role = ApprovalRole.WAREHOUSE_LEAD
            elif reasons:
                status = MatchStatus.REQUIRES_REVIEW
                joined = " ".join(reasons)
                if "Quantity" in joined or "Miktar" in joined or "Warehouse" in joined or "Depo" in joined:
                    assigned_role = ApprovalRole.WAREHOUSE_LEAD
                elif "price" in joined or "fiyat" in joined or "Order" in joined or "Sipariş" in joined:
                    assigned_role = ApprovalRole.BUYER
                else:
                    assigned_role = ApprovalRole.FINANCE_MANAGER
            else:
                status = MatchStatus.SHADOW_APPROVED if shadow_mode else MatchStatus.AUTO_APPROVED
                reasons.append(
                    "All 3-Way Match (PO, Warehouse Receipt, Invoice) and compliance checks passed within tolerance."
                    if is_en else
                    "Tüm 3-Way Mutabakat (Sipariş, Depo, Fatura) ve mevzuat kontrolleri tolerans dahilinde doğrulandı."
                )

            if legal_days_left <= 2 and status == MatchStatus.REQUIRES_REVIEW:
                reasons.append(
                    f"URGENT: Only {legal_days_left} days left in the 7-day statutory dispute window!"
                    if is_en else
                    f"ACİL: 7 günlük yasal itiraz süresinin dolmasına son {legal_days_left} gün kaldı!"
                )

            log = ReconciliationLog(
                tenant_id=tenant.id,
                document_number=doc.document_number,
                po_number=doc.po_number,
                sku=internal_sku,
                status=status,
                assigned_role=assigned_role,
                qty_diff=qty_diff,
                price_diff_percent=price_diff_pct,
                net_amount_diff=round(net_amount_diff, 2),
                iban_mismatch=iban_mismatch,
                legal_dispute_days_left=legal_days_left,
                agent_reasoning=" | ".join(reasons)
            )
            db.add(log)
            logs.append(log)

        db.commit()
        return logs
