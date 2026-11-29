"""Purchase Order, Sales Order, Invoice, and Payment models."""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from .base import BaseModel


@dataclass
class PurchaseOrderItem(BaseModel):
    po_id: int = 0
    product_id: int = 0
    quantity_ordered: int = 0
    quantity_received: int = 0
    unit_cost: float = 0.0
    total_cost: float = 0.0
    product_name: Optional[str] = None
    sku: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PurchaseOrderItem':
        return cls(
            id=data.get('id'),
            po_id=data.get('po_id', 0),
            product_id=data.get('product_id', 0),
            quantity_ordered=data.get('quantity_ordered', 0),
            quantity_received=data.get('quantity_received', 0),
            unit_cost=data.get('unit_cost', 0.0),
            total_cost=data.get('total_cost', 0.0),
            product_name=data.get('product_name'),
            sku=data.get('sku')
        )


@dataclass
class PurchaseOrder(BaseModel):
    po_number: str = ""
    supplier_id: int = 0
    status: str = "draft"
    order_date: str = ""
    expected_date: str = ""
    received_date: Optional[str] = None
    subtotal: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    notes: str = ""
    created_by: Optional[int] = None
    supplier_name: Optional[str] = None
    items: List[PurchaseOrderItem] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PurchaseOrder':
        return cls(
            id=data.get('id'),
            po_number=data.get('po_number', ''),
            supplier_id=data.get('supplier_id', 0),
            status=data.get('status', 'draft'),
            order_date=data.get('order_date', ''),
            expected_date=data.get('expected_date', ''),
            received_date=data.get('received_date'),
            subtotal=data.get('subtotal', 0.0),
            tax_amount=data.get('tax_amount', 0.0),
            total_amount=data.get('total_amount', 0.0),
            notes=data.get('notes', ''),
            created_by=data.get('created_by'),
            created_at=data.get('created_at'),
            supplier_name=data.get('supplier_name')
        )

    @property
    def is_editable(self) -> bool:
        return self.status in ('draft', 'pending')

    @property
    def status_badge(self) -> str:
        badges = {
            'draft': '📝 Draft',
            'pending': '⏳ Pending',
            'confirmed': '✅ Confirmed',
            'received': '📦 Received',
            'cancelled': '❌ Cancelled'
        }
        return badges.get(self.status, self.status)


@dataclass
class SalesOrderItem(BaseModel):
    so_id: int = 0
    product_id: int = 0
    quantity_ordered: int = 0
    quantity_shipped: int = 0
    unit_price: float = 0.0
    discount_percent: float = 0.0
    total_price: float = 0.0
    product_name: Optional[str] = None
    sku: Optional[str] = None

    @property
    def discounted_price(self) -> float:
        return self.unit_price * (1 - self.discount_percent / 100)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SalesOrderItem':
        return cls(
            id=data.get('id'),
            so_id=data.get('so_id', 0),
            product_id=data.get('product_id', 0),
            quantity_ordered=data.get('quantity_ordered', 0),
            quantity_shipped=data.get('quantity_shipped', 0),
            unit_price=data.get('unit_price', 0.0),
            discount_percent=data.get('discount_percent', 0.0),
            total_price=data.get('total_price', 0.0),
            product_name=data.get('product_name'),
            sku=data.get('sku')
        )


@dataclass
class SalesOrder(BaseModel):
    so_number: str = ""
    customer_id: int = 0
    status: str = "draft"
    order_date: str = ""
    required_date: str = ""
    shipped_date: Optional[str] = None
    subtotal: float = 0.0
    discount_amount: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    notes: str = ""
    created_by: Optional[int] = None
    customer_name: Optional[str] = None
    items: List[SalesOrderItem] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SalesOrder':
        return cls(
            id=data.get('id'),
            so_number=data.get('so_number', ''),
            customer_id=data.get('customer_id', 0),
            status=data.get('status', 'draft'),
            order_date=data.get('order_date', ''),
            required_date=data.get('required_date', ''),
            shipped_date=data.get('shipped_date'),
            subtotal=data.get('subtotal', 0.0),
            discount_amount=data.get('discount_amount', 0.0),
            tax_amount=data.get('tax_amount', 0.0),
            total_amount=data.get('total_amount', 0.0),
            notes=data.get('notes', ''),
            created_by=data.get('created_by'),
            created_at=data.get('created_at'),
            customer_name=data.get('customer_name')
        )

    @property
    def is_editable(self) -> bool:
        return self.status in ('draft', 'pending')

    @property
    def status_badge(self) -> str:
        badges = {
            'draft': '📝 Draft',
            'pending': '⏳ Pending',
            'confirmed': '✅ Confirmed',
            'shipped': '🚚 Shipped',
            'delivered': '✅ Delivered',
            'cancelled': '❌ Cancelled'
        }
        return badges.get(self.status, self.status)


@dataclass
class Invoice(BaseModel):
    invoice_number: str = ""
    invoice_type: str = ""
    reference_id: int = 0
    customer_id: Optional[int] = None
    supplier_id: Optional[int] = None
    invoice_date: str = ""
    due_date: str = ""
    subtotal: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    amount_paid: float = 0.0
    status: str = "unpaid"
    notes: str = ""
    party_name: Optional[str] = None

    @property
    def balance_due(self) -> float:
        return self.total_amount - self.amount_paid

    @property
    def is_overdue(self) -> bool:
        from datetime import date
        if self.due_date and self.status == 'unpaid':
            due = date.fromisoformat(self.due_date)
            return date.today() > due
        return False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Invoice':
        return cls(
            id=data.get('id'),
            invoice_number=data.get('invoice_number', ''),
            invoice_type=data.get('invoice_type', ''),
            reference_id=data.get('reference_id', 0),
            customer_id=data.get('customer_id'),
            supplier_id=data.get('supplier_id'),
            invoice_date=data.get('invoice_date', ''),
            due_date=data.get('due_date', ''),
            subtotal=data.get('subtotal', 0.0),
            tax_amount=data.get('tax_amount', 0.0),
            total_amount=data.get('total_amount', 0.0),
            amount_paid=data.get('amount_paid', 0.0),
            status=data.get('status', 'unpaid'),
            notes=data.get('notes', ''),
            created_at=data.get('created_at'),
            party_name=data.get('party_name')
        )


@dataclass
class Payment(BaseModel):
    invoice_id: int = 0
    payment_date: str = ""
    amount: float = 0.0
    payment_method: str = "cash"
    reference_number: str = ""
    notes: str = ""
    created_by: Optional[int] = None
    invoice_number: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Payment':
        return cls(
            id=data.get('id'),
            invoice_id=data.get('invoice_id', 0),
            payment_date=data.get('payment_date', ''),
            amount=data.get('amount', 0.0),
            payment_method=data.get('payment_method', 'cash'),
            reference_number=data.get('reference_number', ''),
            notes=data.get('notes', ''),
            created_by=data.get('created_by'),
            created_at=data.get('created_at'),
            invoice_number=data.get('invoice_number')
        )
