from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.domain import Base, Tenant, MatchStatus, ApprovalRole
from app.schemas.erp import (
    TenantCreate, ToleranceRuleUpdate, VendorProfileCreate, ProductAliasCreate,
    PurchaseOrderCreate, POItemCreate, WarehouseReceiptCreate, SupplierDocumentCreate
)
from app.services.ingestion import IngestionService
from app.services.reconciler import ReconciliationEngine

engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

def test_end_to_end_reconciliation_scenarios():
    db = TestingSessionLocal()
    try:
        # 1. Tenant Kaydı ve Kurallar (Canlı Mod: shadow_mode=False)
        IngestionService.register_tenant(db, TenantCreate(company_name="Test A.Ş.", tax_id="1111111111", preferred_lang="TR"))
        tenant = db.query(Tenant).filter(Tenant.tax_id == "1111111111").first()
        assert tenant is not None

        IngestionService.upsert_tolerance_rules(db, tenant.id, ToleranceRuleUpdate(shadow_mode=False, max_auto_approve_amount=2000.0))
        IngestionService.upsert_vendor(db, tenant.id, VendorProfileCreate(vendor_name="ABC Tedarik", tax_id="2222222222", verified_iban="TR100001"))
        IngestionService.upsert_product_alias(db, tenant.id, ProductAliasCreate(supplier_tax_id="2222222222", supplier_sku="KOLI-10", internal_sku="SKU-A", uom_conversion_factor=10.0))

        # 2. Sipariş (100 Adet x 10 TL) & Parçalı Depo Teslimatı (60 + 40 = 100 Adet)
        IngestionService.ingest_purchase_order(db, tenant.id, PurchaseOrderCreate(
            po_number="PO-01", supplier_name="ABC Tedarik", supplier_tax_id="2222222222",
            items=[POItemCreate(sku="SKU-A", product_name="Kablo", ordered_qty=100, unit_price=10.0, vat_rate=20.0)]
        ))
        IngestionService.ingest_warehouse_receipt(db, tenant.id, WarehouseReceiptCreate(receipt_number="R-1", po_number="PO-01", sku="SKU-A", received_qty=60))
        IngestionService.ingest_warehouse_receipt(db, tenant.id, WarehouseReceiptCreate(receipt_number="R-2", po_number="PO-01", sku="SKU-A", received_qty=40))

        # 3. Senaryo A: Koli dönüşümü ile Tam Eşleşme (10 Koli = 100 Adet -> AUTO_APPROVED)
        IngestionService.ingest_supplier_document(db, tenant.id, SupplierDocumentCreate(
            supplier_tax_id="2222222222", document_number="INV-OK", po_number="PO-01", sku="KOLI-10",
            billed_qty=10, billed_unit_price=100.0, billed_vat_rate=20.0, declared_total_amount=1200.0,
            supplier_iban="TR100001", issue_date=datetime.now(timezone.utc).replace(tzinfo=None)
        ))
        logs_ok = ReconciliationEngine.run_for_document(db, tenant, "INV-OK")
        assert logs_ok[0].status == MatchStatus.AUTO_APPROVED

        # 4. Senaryo B: IBAN Değişikliği & Yasal Süre Uyarısı (-> REQUIRES_REVIEW & CFO)
        IngestionService.ingest_supplier_document(db, tenant.id, SupplierDocumentCreate(
            supplier_tax_id="2222222222", document_number="INV-FRAUD", po_number="PO-01", sku="SKU-A",
            billed_qty=100, billed_unit_price=10.0, billed_vat_rate=20.0, declared_total_amount=1200.0,
            supplier_iban="TR999999", issue_date=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=6)
        ))
        logs_fraud = ReconciliationEngine.run_for_document(db, tenant, "INV-FRAUD")
        assert logs_fraud[0].status == MatchStatus.REQUIRES_REVIEW
        assert logs_fraud[0].assigned_role == ApprovalRole.CFO
        assert logs_fraud[0].iban_mismatch is True
    finally:
        db.close()
