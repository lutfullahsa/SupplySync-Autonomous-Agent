from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class TenantCreate(BaseModel):
    company_name: str
    tax_id: str
    preferred_lang: str = Field(default="TR", pattern="^(TR|EN)$")

class ToleranceRuleUpdate(BaseModel):
    qty_tolerance_percent: float = 2.0
    price_tolerance_percent: float = 1.0
    fx_tolerance_percent: float = 1.5
    discount_tolerance_percent: float = 0.0
    strict_vat_match: bool = True
    max_freight_allowance: float = 500.0
    receipt_wait_hours: int = 48
    max_auto_approve_amount: float = 5000.0
    shadow_mode: bool = True
    auto_update_erp: bool = True
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None


class VendorProfileCreate(BaseModel):
    vendor_name: str
    tax_id: str
    contact_email: Optional[str] = None
    verified_iban: Optional[str] = None
    is_trusted_vendor: bool = False


class ProductAliasCreate(BaseModel):
    supplier_tax_id: str
    supplier_sku: str
    internal_sku: str
    uom_conversion_factor: float = 1.0
class POItemCreate(BaseModel):
    sku: str
    product_name: str
    ordered_qty: float
    unit_price: float
    discount_rate: float = 0.0
    vat_rate: float = 20.0

class PurchaseOrderCreate(BaseModel):
    po_number: str
    supplier_name: str
    supplier_tax_id: str
    currency: str = "TRY"
    agreed_exchange_rate: float = 1.0
    items: List[POItemCreate]

class WarehouseReceiptCreate(BaseModel):
    receipt_number: str
    po_number: str
    sku: str
    received_qty: float
    damaged_qty: float = 0.0
    warehouse_note: Optional[str] = None

class SupplierDocumentCreate(BaseModel):
    supplier_tax_id: str
    document_number: str
    document_type: str = Field(default="INVOICE", pattern="^(INVOICE|WAYBILL|CREDIT_NOTE)$")
    reference_doc_number: Optional[str] = None
    po_number: str
    sku: str
    is_freight_line: bool = False
    billed_qty: float
    billed_unit_price: float
    billed_discount_rate: float = 0.0
    billed_vat_rate: float = 20.0
    document_currency: str = "TRY"
    applied_exchange_rate: float = 1.0
    declared_total_amount: float
    supplier_iban: Optional[str] = None
    issue_date: datetime
    raw_extracted_text: Optional[str] = None

class HumanDecisionRequest(BaseModel):
    action: str
    reviewer_note: Optional[str] = None