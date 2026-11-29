"""Product, Category, and Inventory models."""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from .base import BaseModel, AuditMixin


@dataclass
class Category(BaseModel, AuditMixin):
    name: str = ""
    description: str = ""
    parent_id: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Category':
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            description=data.get('description', ''),
            parent_id=data.get('parent_id'),
            is_active=data.get('is_active', 1),
            created_at=data.get('created_at')
        )

    def validate(self) -> bool:
        return bool(self.name and self.name.strip())


@dataclass
class Product(BaseModel, AuditMixin):
    sku: str = ""
    name: str = ""
    description: str = ""
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    unit_price: float = 0.0
    cost_price: float = 0.0
    reorder_level: int = 10
    reorder_quantity: int = 50
    unit_of_measure: str = "pcs"
    # Joined fields
    category_name: Optional[str] = None
    supplier_name: Optional[str] = None
    quantity_on_hand: int = 0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Product':
        return cls(
            id=data.get('id'),
            sku=data.get('sku', ''),
            name=data.get('name', ''),
            description=data.get('description', ''),
            category_id=data.get('category_id'),
            supplier_id=data.get('supplier_id'),
            unit_price=data.get('unit_price', 0.0),
            cost_price=data.get('cost_price', 0.0),
            reorder_level=data.get('reorder_level', 10),
            reorder_quantity=data.get('reorder_quantity', 50),
            unit_of_measure=data.get('unit_of_measure', 'pcs'),
            is_active=data.get('is_active', 1),
            created_at=data.get('created_at'),
            category_name=data.get('category_name'),
            supplier_name=data.get('supplier_name'),
            quantity_on_hand=data.get('quantity_on_hand', 0)
        )

    def validate(self) -> bool:
        return bool(self.sku and self.name and self.unit_price >= 0)

    @property
    def profit_margin(self) -> float:
        if self.unit_price > 0:
            return ((self.unit_price - self.cost_price) / self.unit_price) * 100
        return 0.0

    @property
    def needs_reorder(self) -> bool:
        return self.quantity_on_hand <= self.reorder_level


@dataclass
class Inventory(BaseModel):
    product_id: int = 0
    quantity_on_hand: int = 0
    quantity_reserved: int = 0
    quantity_on_order: int = 0
    last_updated: Optional[str] = None

    @property
    def quantity_available(self) -> int:
        return self.quantity_on_hand - self.quantity_reserved

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Inventory':
        return cls(
            id=data.get('id'),
            product_id=data.get('product_id', 0),
            quantity_on_hand=data.get('quantity_on_hand', 0),
            quantity_reserved=data.get('quantity_reserved', 0),
            quantity_on_order=data.get('quantity_on_order', 0),
            last_updated=data.get('last_updated')
        )


@dataclass
class StockMovement(BaseModel):
    product_id: int = 0
    movement_type: str = ""
    quantity: int = 0
    reference_id: Optional[int] = None
    reference_type: Optional[str] = None
    notes: str = ""
    created_by: Optional[int] = None
    product_name: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StockMovement':
        return cls(
            id=data.get('id'),
            product_id=data.get('product_id', 0),
            movement_type=data.get('movement_type', ''),
            quantity=data.get('quantity', 0),
            reference_id=data.get('reference_id'),
            reference_type=data.get('reference_type'),
            notes=data.get('notes', ''),
            created_by=data.get('created_by'),
            created_at=data.get('created_at'),
            product_name=data.get('product_name')
        )
