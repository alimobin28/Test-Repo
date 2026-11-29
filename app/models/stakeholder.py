"""Supplier, Customer, and Employee models."""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from .base import BaseModel, AuditMixin


@dataclass
class Supplier(BaseModel, AuditMixin):
    supplier_code: str = ""
    name: str = ""
    contact_person: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    city: str = ""
    country: str = ""
    payment_terms: int = 30
    credit_limit: float = 0.0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Supplier':
        return cls(
            id=data.get('id'),
            supplier_code=data.get('supplier_code', ''),
            name=data.get('name', ''),
            contact_person=data.get('contact_person', ''),
            email=data.get('email', ''),
            phone=data.get('phone', ''),
            address=data.get('address', ''),
            city=data.get('city', ''),
            country=data.get('country', ''),
            payment_terms=data.get('payment_terms', 30),
            credit_limit=data.get('credit_limit', 0.0),
            is_active=data.get('is_active', 1),
            created_at=data.get('created_at')
        )

    def validate(self) -> bool:
        return bool(self.name and self.supplier_code)


@dataclass
class Customer(BaseModel, AuditMixin):
    customer_code: str = ""
    name: str = ""
    contact_person: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    city: str = ""
    country: str = ""
    credit_limit: float = 0.0
    outstanding_balance: float = 0.0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Customer':
        return cls(
            id=data.get('id'),
            customer_code=data.get('customer_code', ''),
            name=data.get('name', ''),
            contact_person=data.get('contact_person', ''),
            email=data.get('email', ''),
            phone=data.get('phone', ''),
            address=data.get('address', ''),
            city=data.get('city', ''),
            country=data.get('country', ''),
            credit_limit=data.get('credit_limit', 0.0),
            outstanding_balance=data.get('outstanding_balance', 0.0),
            is_active=data.get('is_active', 1),
            created_at=data.get('created_at')
        )

    def validate(self) -> bool:
        return bool(self.name and self.customer_code)

    @property
    def available_credit(self) -> float:
        return self.credit_limit - self.outstanding_balance


@dataclass
class Employee(BaseModel, AuditMixin):
    employee_code: str = ""
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    phone: str = ""
    department: str = ""
    position: str = ""
    hire_date: str = ""
    salary: float = 0.0
    user_id: Optional[int] = None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Employee':
        return cls(
            id=data.get('id'),
            employee_code=data.get('employee_code', ''),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            email=data.get('email', ''),
            phone=data.get('phone', ''),
            department=data.get('department', ''),
            position=data.get('position', ''),
            hire_date=data.get('hire_date', ''),
            salary=data.get('salary', 0.0),
            user_id=data.get('user_id'),
            is_active=data.get('is_active', 1),
            created_at=data.get('created_at')
        )

    def validate(self) -> bool:
        return bool(self.first_name and self.last_name and self.employee_code)
