from typing import Any
from app.core.crypto import encrypt_secret
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from app.models.domain import (
    Tenant, ToleranceRule, VendorProfile, ProductAlias,
    PurchaseOrder, POItem, WarehouseReceipt, SupplierDocument
)
from app.schemas.erp import (
    TenantCreate, ToleranceRuleUpdate, VendorProfileCreate, ProductAliasCreate,
    PurchaseOrderCreate, WarehouseReceiptCreate, SupplierDocumentCreate
)
from app.core.security import generate_api_key

class IngestionService:
    """Manuel form/Excel, harici ERP API ve MCP AI asistanlarından gelen verileri tek merkezden işler."""

    @staticmethod
    def register_tenant(db: Session, payload: TenantCreate) -> dict:
        raw_key, hashed_key = generate_api_key()
        tenant = Tenant(
            company_name=payload.company_name,
            tax_id=payload.tax_id,
            api_key_hash=hashed_key,
            preferred_lang=payload.preferred_lang
        )
        db.add(tenant)
        db.flush()

        default_rules = ToleranceRule(tenant_id=tenant.id)
        db.add(default_rules)
        try:
            db.commit()
            db.refresh(tenant)
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=400, detail="Bu vergi numarası (tax_id) ile kayıtlı şirket zaten mevcut.")

        return {
            "tenant_id": str(tenant.id),
            "company_name": tenant.company_name,
            "api_key": raw_key,
            "note": "Bu API anahtarını güvenli bir yerde saklayın; REST API, Web Panel ve MCP girişlerinde kullanılacaktır."
        }

    @staticmethod
    def upsert_tolerance_rules(db: Session, tenant_id, payload: ToleranceRuleUpdate) -> ToleranceRule:
        rule = db.query(ToleranceRule).filter(ToleranceRule.tenant_id == tenant_id).first()
        if not rule:
            rule = ToleranceRule(tenant_id=tenant_id)
            db.add(rule)
        update_data = payload.model_dump(exclude_unset=True)
        if "smtp_password" in update_data and update_data["smtp_password"]:
            update_data["smtp_password"] = encrypt_secret(update_data["smtp_password"])
        for k, v in update_data.items():
            setattr(rule, k, v)
        db.commit()
        db.refresh(rule)
        return rule

    @staticmethod
    def seed_demo_scenario(db: Session, tenant: Tenant) -> str:
        suffix = datetime.now(timezone.utc).strftime("%H%M%S")
        doc_no = f"DEMO-INV-{suffix}"
        po_no = f"DEMO-PO-{suffix}"
        tax_id = f"999{suffix}"
        is_en = (tenant.preferred_lang or "TR").upper() == "EN"

        vendor = VendorProfile(
            tenant_id=tenant.id,
            vendor_name="GlobalTech Industrial Supply" if is_en else "Anadolu Endüstriyel Tedarik A.Ş.",
            tax_id=tax_id,
            contact_email="billing@globaltech-demo.com",
            verified_iban="TR100000000000000000000001"
        )
        db.add(vendor)

        po = PurchaseOrder(
            tenant_id=tenant.id,
            po_number=po_no,
            supplier_name=vendor.vendor_name,
            supplier_tax_id=tax_id
        )
        db.add(po)
        db.flush()

        db.add(POItem(
            po_id=po.id,
            sku="SENS-900",
            product_name="Precision Pressure Sensor" if is_en else "Hassas Basınç Sensörü",
            ordered_qty=100.0,
            unit_price=50.0,
            vat_rate=20.0
        ))

        db.add(WarehouseReceipt(
            tenant_id=tenant.id,
            receipt_number=f"REC-{suffix}",
            po_number=po_no,
            sku="SENS-900",
            received_qty=90.0,
            damaged_qty=10.0,
            warehouse_note="10 units damaged in transit" if is_en else "10 adet taşıma sırasında hasarlı teslim alındı"
        ))

        db.add(SupplierDocument(
            tenant_id=tenant.id,
            supplier_tax_id=tax_id,
            document_number=doc_no,
            po_number=po_no,
            sku="SENS-900",
            billed_qty=100.0,
            billed_unit_price=55.0,
            billed_vat_rate=20.0,
            declared_total_amount=6600.0,
            supplier_iban="TR990000000000000000000099",
            issue_date=datetime.now(timezone.utc).replace(tzinfo=None)
        ))

        db.commit()
        return doc_no


    @staticmethod
    def upsert_vendor(db: Session, tenant_id: Any, payload: VendorProfileCreate) -> VendorProfile:
        vendor = db.query(VendorProfile).filter(
            VendorProfile.tenant_id == tenant_id,
            VendorProfile.tax_id == payload.tax_id
        ).first()
        if vendor:
            vendor.vendor_name = payload.vendor_name
            vendor.contact_email = payload.contact_email
            vendor.verified_iban = payload.verified_iban
            vendor.is_trusted_vendor = payload.is_trusted_vendor
        else:
            vendor = VendorProfile(tenant_id=tenant_id, **payload.model_dump())
            db.add(vendor)
        db.commit()
        db.refresh(vendor)
        return vendor

    @staticmethod
    def upsert_product_alias(db: Session, tenant_id: Any, payload: ProductAliasCreate) -> ProductAlias:
        alias = db.query(ProductAlias).filter(
            ProductAlias.tenant_id == tenant_id,
            ProductAlias.supplier_tax_id == payload.supplier_tax_id,
            ProductAlias.supplier_sku == payload.supplier_sku
        ).first()
        if alias:
            alias.internal_sku = payload.internal_sku
            alias.uom_conversion_factor = payload.uom_conversion_factor
        else:
            alias = ProductAlias(tenant_id=tenant_id, **payload.model_dump())
            db.add(alias)
        db.commit()
        db.refresh(alias)
        return alias

    @staticmethod
    def ingest_purchase_order(db: Session, tenant_id: Any, payload: PurchaseOrderCreate) -> PurchaseOrder:
        po = PurchaseOrder(
            tenant_id=tenant_id,
            po_number=payload.po_number,
            supplier_name=payload.supplier_name,
            supplier_tax_id=payload.supplier_tax_id,
            currency=payload.currency,
            agreed_exchange_rate=payload.agreed_exchange_rate
        )
        db.add(po)
        db.flush()
        for item in payload.items:
            db.add(POItem(po_id=po.id, **item.model_dump()))
        db.commit()
        db.refresh(po)
        return po

    @staticmethod
    def ingest_warehouse_receipt(db: Session, tenant_id: Any, payload: WarehouseReceiptCreate) -> WarehouseReceipt:
        receipt = WarehouseReceipt(tenant_id=tenant_id, **payload.model_dump())
        db.add(receipt)
        db.commit()
        db.refresh(receipt)
        return receipt

    @staticmethod
    def ingest_supplier_document(db: Session, tenant_id: Any, payload: SupplierDocumentCreate) -> SupplierDocument:
        doc = SupplierDocument(tenant_id=tenant_id, **payload.model_dump())
        db.add(doc)
        try:
            db.commit()
            db.refresh(doc)
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail=f"Mükerrer Kayıt Engellendi: {payload.document_number} numaralı belgedeki {payload.sku} satırı daha önce işlenmiş."
            )
        return doc
