import io
from datetime import datetime
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_tenant
from app.models.domain import Tenant
from app.schemas.erp import (
    TenantCreate, ToleranceRuleUpdate, VendorProfileCreate, ProductAliasCreate,
    PurchaseOrderCreate, WarehouseReceiptCreate, SupplierDocumentCreate
)
from app.services.ingestion import IngestionService

router = APIRouter()

@router.post("/tenants/register", summary="Yeni Firma Kaydı & API Key Oluştur")
def register_tenant(payload: TenantCreate, db: Session = Depends(get_db)):
    return IngestionService.register_tenant(db, payload)

@router.put("/tenants/tolerances", summary="Tolerans Kurallarını Güncelle")
def update_tolerances(
    payload: ToleranceRuleUpdate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    rule = IngestionService.upsert_tolerance_rules(db, tenant.id, payload)
    return {"status": "updated", "shadow_mode": rule.shadow_mode, "max_auto_approve_amount": rule.max_auto_approve_amount}

@router.post("/vendors", summary="Tedarikçi ve Onaylı IBAN Kaydet")
def create_or_update_vendor(
    payload: VendorProfileCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    vendor = IngestionService.upsert_vendor(db, tenant.id, payload)
    return {"status": "saved", "vendor_id": str(vendor.id), "tax_id": vendor.tax_id}

@router.post("/product-aliases", summary="Tedarikçi SKU ve Birim Dönüşümü Tanımla")
def create_or_update_alias(
    payload: ProductAliasCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    alias = IngestionService.upsert_product_alias(db, tenant.id, payload)
    return {"status": "saved", "supplier_sku": alias.supplier_sku, "internal_sku": alias.internal_sku}

@router.post("/purchase-orders", summary="Satın Alma Siparişi (PO) Yükle")
def ingest_po(
    payload: PurchaseOrderCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    po = IngestionService.ingest_purchase_order(db, tenant.id, payload)
    return {"status": "ingested", "po_number": po.po_number, "item_count": len(po.items)}

@router.post("/warehouse-receipts", summary="Depo Mal Kabul Kaydı Gir")
def ingest_receipt(
    payload: WarehouseReceiptCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    receipt = IngestionService.ingest_warehouse_receipt(db, tenant.id, payload)
    return {"status": "ingested", "receipt_id": str(receipt.id), "po_number": receipt.po_number}

@router.post("/supplier-documents", summary="Tedarikçi Fatura/İrsaliye Satırı Gir")
def ingest_document(
    payload: SupplierDocumentCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    doc = IngestionService.ingest_supplier_document(db, tenant.id, payload)
    return {"status": "ingested", "document_id": str(doc.id), "document_number": doc.document_number}

@router.post("/supplier-documents/upload-csv", summary="Toplu Fatura/İrsaliye CSV Yükle")
async def upload_documents_csv(
    file: UploadFile = File(...),
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Lütfen geçerli bir .csv dosyası yükleyin.")
    
    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))
    inserted_count = 0
    errors = []

    for idx, row in df.iterrows():
        try:
            payload = SupplierDocumentCreate(
                supplier_tax_id=str(row["supplier_tax_id"]),
                document_number=str(row["document_number"]),
                document_type=str(row.get("document_type", "INVOICE")),
                po_number=str(row["po_number"]),
                sku=str(row["sku"]),
                is_freight_line=bool(row.get("is_freight_line", False)),
                billed_qty=float(row["billed_qty"]),
                billed_unit_price=float(row["billed_unit_price"]),
                billed_discount_rate=float(row.get("billed_discount_rate", 0.0)),
                billed_vat_rate=float(row.get("billed_vat_rate", 20.0)),
                document_currency=str(row.get("document_currency", "TRY")),
                applied_exchange_rate=float(row.get("applied_exchange_rate", 1.0)),
                declared_total_amount=float(row["declared_total_amount"]),
                supplier_iban=str(row["supplier_iban"]) if pd.notna(row.get("supplier_iban")) else None,
                issue_date=datetime.fromisoformat(str(row["issue_date"]))
            )
            IngestionService.ingest_supplier_document(db, tenant.id, payload)
            inserted_count += 1
        except Exception as e:
            errors.append({"row": int(str(idx)) + 2, "error": str(e)})

    return {"inserted_count": inserted_count, "error_count": len(errors), "errors": errors}
