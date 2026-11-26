import uuid
from datetime import datetime, timezone
from typing import Optional, List
from enum import Enum as PyEnum
from sqlalchemy import (
    String, Float, Integer, DateTime, ForeignKey, Enum, Text, Boolean, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

class Base(DeclarativeBase):
    pass

class MatchStatus(str, PyEnum):
    PENDING = "PENDING"
    AWAITING_RECEIPT = "AWAITING_RECEIPT"
    AUTO_APPROVED = "AUTO_APPROVED"
    SHADOW_APPROVED = "SHADOW_APPROVED"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    DUPLICATE_BLOCKED = "DUPLICATE_BLOCKED"
    REJECTED = "REJECTED"

class ApprovalRole(str, PyEnum):
    NONE = "NONE"
    WAREHOUSE_LEAD = "WAREHOUSE_LEAD"
    BUYER = "BUYER"
    FINANCE_MANAGER = "FINANCE_MANAGER"
    CFO = "CFO"

class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    tax_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    api_key_hash: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    preferred_lang: Mapped[str] = mapped_column(String(5), default="TR")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    tolerance_rule: Mapped["ToleranceRule"] = relationship("ToleranceRule", back_populates="tenant", uselist=False)
    purchase_orders: Mapped[List["PurchaseOrder"]] = relationship("PurchaseOrder", back_populates="tenant")

class ToleranceRule(Base):
    __tablename__ = "tolerance_rules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), unique=True, nullable=False)
    qty_tolerance_percent: Mapped[float] = mapped_column(Float, default=2.0)
    price_tolerance_percent: Mapped[float] = mapped_column(Float, default=1.0)
    fx_tolerance_percent: Mapped[float] = mapped_column(Float, default=1.5)
    discount_tolerance_percent: Mapped[float] = mapped_column(Float, default=0.0)
    strict_vat_match: Mapped[bool] = mapped_column(Boolean, default=True)
    max_freight_allowance: Mapped[float] = mapped_column(Float, default=500.0)
    receipt_wait_hours: Mapped[int] = mapped_column(Integer, default=48)
    max_auto_approve_amount: Mapped[float] = mapped_column(Float, default=5000.0)
    shadow_mode: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_update_erp: Mapped[bool] = mapped_column(Boolean, default=True)
    smtp_host: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    smtp_port: Mapped[int] = mapped_column(Integer, default=587)
    smtp_user: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    smtp_password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="tolerance_rule")

class VendorProfile(Base):
    __tablename__ = "vendor_profiles"
    __table_args__ = (UniqueConstraint("tenant_id", "tax_id", name="uq_tenant_vendor"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    vendor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    tax_id: Mapped[str] = mapped_column(String(50), nullable=False)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    verified_iban: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_trusted_vendor: Mapped[bool] = mapped_column(Boolean, default=False)


class ProductAlias(Base):
    __tablename__ = "product_aliases"
    __table_args__ = (UniqueConstraint("tenant_id", "supplier_tax_id", "supplier_sku", name="uq_vendor_sku"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    supplier_tax_id: Mapped[str] = mapped_column(String(50), nullable=False)
    supplier_sku: Mapped[str] = mapped_column(String(100), nullable=False)
    internal_sku: Mapped[str] = mapped_column(String(100), nullable=False)
    uom_conversion_factor: Mapped[float] = mapped_column(Float, default=1.0)

class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    po_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    supplier_name: Mapped[str] = mapped_column(String(255), nullable=False)
    supplier_tax_id: Mapped[str] = mapped_column(String(50), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="TRY")
    agreed_exchange_rate: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(50), default="OPEN")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="purchase_orders")
    items: Mapped[List["POItem"]] = relationship("POItem", back_populates="purchase_order", cascade="all, delete-orphan")
class POItem(Base):
    __tablename__ = "po_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    po_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    ordered_qty: Mapped[float] = mapped_column(Float, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    discount_rate: Mapped[float] = mapped_column(Float, default=0.0)
    vat_rate: Mapped[float] = mapped_column(Float, default=20.0)

    purchase_order: Mapped["PurchaseOrder"] = relationship("PurchaseOrder", back_populates="items")

class WarehouseReceipt(Base):
    __tablename__ = "warehouse_receipts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    receipt_number: Mapped[str] = mapped_column(String(100), nullable=False)
    po_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(100), nullable=False)
    received_qty: Mapped[float] = mapped_column(Float, nullable=False)
    damaged_qty: Mapped[float] = mapped_column(Float, default=0.0)
    warehouse_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class SupplierDocument(Base):
    __tablename__ = "supplier_documents"
    __table_args__ = (
        UniqueConstraint("tenant_id", "supplier_tax_id", "document_number", "sku", name="uq_prevent_duplicate_line"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    supplier_tax_id: Mapped[str] = mapped_column(String(50), nullable=False)
    document_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    document_type: Mapped[str] = mapped_column(String(20), default="INVOICE")
    reference_doc_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    po_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(100), nullable=False)
    is_freight_line: Mapped[bool] = mapped_column(Boolean, default=False)
    billed_qty: Mapped[float] = mapped_column(Float, nullable=False)
    billed_unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    billed_discount_rate: Mapped[float] = mapped_column(Float, default=0.0)
    billed_vat_rate: Mapped[float] = mapped_column(Float, default=20.0)
    document_currency: Mapped[str] = mapped_column(String(10), default="TRY")
    applied_exchange_rate: Mapped[float] = mapped_column(Float, default=1.0)
    declared_total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    supplier_iban: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    issue_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    raw_extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class ReconciliationLog(Base):
    __tablename__ = "reconciliation_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    document_number: Mapped[str] = mapped_column(String(100), nullable=False)
    po_number: Mapped[str] = mapped_column(String(100), nullable=False)
    sku: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[MatchStatus] = mapped_column(Enum(MatchStatus), default=MatchStatus.PENDING)
    assigned_role: Mapped[ApprovalRole] = mapped_column(Enum(ApprovalRole), default=ApprovalRole.NONE)
    qty_diff: Mapped[float] = mapped_column(Float, default=0.0)
    price_diff_percent: Mapped[float] = mapped_column(Float, default=0.0)
    fx_diff_percent: Mapped[float] = mapped_column(Float, default=0.0)
    discount_diff_percent: Mapped[float] = mapped_column(Float, default=0.0)
    vat_mismatch: Mapped[bool] = mapped_column(Boolean, default=False)
    arithmetic_mismatch: Mapped[bool] = mapped_column(Boolean, default=False)
    iban_mismatch: Mapped[bool] = mapped_column(Boolean, default=False)
    legal_dispute_days_left: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    net_amount_diff: Mapped[float] = mapped_column(Float, default=0.0)
    agent_reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    draft_action_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
