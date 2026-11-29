"""Supplier, Customer, and Employee services."""
from typing import Optional, List
from ..models.stakeholder import Supplier, Customer, Employee
from ..database.connection import execute_query, execute_write


class SupplierService:
    @staticmethod
    def create(supplier_code: str, name: str, contact_person: str, email: str,
               phone: str, address: str, city: str, country: str,
               payment_terms: int, credit_limit: float) -> int:
        s = Supplier(supplier_code=supplier_code, name=name)
        if not s.validate():
            raise ValueError("Supplier code and name are required")
        existing = execute_query("SELECT id FROM suppliers WHERE supplier_code=?", (supplier_code,))
        if existing:
            raise ValueError(f"Supplier code '{supplier_code}' already exists")
        return execute_write(
            """INSERT INTO suppliers (supplier_code, name, contact_person, email, phone,
               address, city, country, payment_terms, credit_limit)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (supplier_code, name, contact_person, email, phone,
             address, city, country, payment_terms, credit_limit)
        )

    @staticmethod
    def get_all(active_only: bool = True) -> List[Supplier]:
        q = "SELECT * FROM suppliers"
        if active_only:
            q += " WHERE is_active=1"
        q += " ORDER BY name"
        return [Supplier.from_dict(r) for r in execute_query(q)]

    @staticmethod
    def get_by_id(supplier_id: int) -> Optional[Supplier]:
        rows = execute_query("SELECT * FROM suppliers WHERE id=?", (supplier_id,))
        return Supplier.from_dict(rows[0]) if rows else None

    @staticmethod
    def update(supplier_id: int, name: str, contact_person: str, email: str,
               phone: str, address: str, city: str, country: str,
               payment_terms: int, credit_limit: float):
        execute_write(
            """UPDATE suppliers SET name=?, contact_person=?, email=?, phone=?,
               address=?, city=?, country=?, payment_terms=?, credit_limit=? WHERE id=?""",
            (name, contact_person, email, phone, address, city, country,
             payment_terms, credit_limit, supplier_id)
        )

    @staticmethod
    def deactivate(supplier_id: int):
        execute_write("UPDATE suppliers SET is_active=0 WHERE id=?", (supplier_id,))


class CustomerService:
    @staticmethod
    def create(customer_code: str, name: str, contact_person: str, email: str,
               phone: str, address: str, city: str, country: str,
               credit_limit: float) -> int:
        c = Customer(customer_code=customer_code, name=name)
        if not c.validate():
            raise ValueError("Customer code and name are required")
        existing = execute_query("SELECT id FROM customers WHERE customer_code=?", (customer_code,))
        if existing:
            raise ValueError(f"Customer code '{customer_code}' already exists")
        return execute_write(
            """INSERT INTO customers (customer_code, name, contact_person, email, phone,
               address, city, country, credit_limit) VALUES (?,?,?,?,?,?,?,?,?)""",
            (customer_code, name, contact_person, email, phone,
             address, city, country, credit_limit)
        )

    @staticmethod
    def get_all(active_only: bool = True) -> List[Customer]:
        q = "SELECT * FROM customers"
        if active_only:
            q += " WHERE is_active=1"
        q += " ORDER BY name"
        return [Customer.from_dict(r) for r in execute_query(q)]

    @staticmethod
    def get_by_id(customer_id: int) -> Optional[Customer]:
        rows = execute_query("SELECT * FROM customers WHERE id=?", (customer_id,))
        return Customer.from_dict(rows[0]) if rows else None

    @staticmethod
    def update(customer_id: int, name: str, contact_person: str, email: str,
               phone: str, address: str, city: str, country: str, credit_limit: float):
        execute_write(
            """UPDATE customers SET name=?, contact_person=?, email=?, phone=?,
               address=?, city=?, country=?, credit_limit=? WHERE id=?""",
            (name, contact_person, email, phone, address, city, country, credit_limit, customer_id)
        )

    @staticmethod
    def update_balance(customer_id: int, amount_delta: float):
        execute_write(
            "UPDATE customers SET outstanding_balance = outstanding_balance + ? WHERE id=?",
            (amount_delta, customer_id)
        )

    @staticmethod
    def deactivate(customer_id: int):
        execute_write("UPDATE customers SET is_active=0 WHERE id=?", (customer_id,))


class EmployeeService:
    @staticmethod
    def create(employee_code: str, first_name: str, last_name: str, email: str,
               phone: str, department: str, position: str, hire_date: str,
               salary: float, user_id: Optional[int] = None) -> int:
        e = Employee(employee_code=employee_code, first_name=first_name, last_name=last_name)
        if not e.validate():
            raise ValueError("Employee code, first name, and last name are required")
        existing = execute_query("SELECT id FROM employees WHERE employee_code=?", (employee_code,))
        if existing:
            raise ValueError(f"Employee code '{employee_code}' already exists")
        return execute_write(
            """INSERT INTO employees (employee_code, first_name, last_name, email, phone,
               department, position, hire_date, salary, user_id)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (employee_code, first_name, last_name, email, phone,
             department, position, hire_date, salary, user_id)
        )

    @staticmethod
    def get_all(active_only: bool = True) -> List[Employee]:
        q = "SELECT * FROM employees"
        if active_only:
            q += " WHERE is_active=1"
        q += " ORDER BY last_name, first_name"
        return [Employee.from_dict(r) for r in execute_query(q)]

    @staticmethod
    def get_by_id(emp_id: int) -> Optional[Employee]:
        rows = execute_query("SELECT * FROM employees WHERE id=?", (emp_id,))
        return Employee.from_dict(rows[0]) if rows else None

    @staticmethod
    def update(emp_id: int, first_name: str, last_name: str, email: str,
               phone: str, department: str, position: str, salary: float):
        execute_write(
            """UPDATE employees SET first_name=?, last_name=?, email=?, phone=?,
               department=?, position=?, salary=? WHERE id=?""",
            (first_name, last_name, email, phone, department, position, salary, emp_id)
        )

    @staticmethod
    def deactivate(emp_id: int):
        execute_write("UPDATE employees SET is_active=0 WHERE id=?", (emp_id,))

    @staticmethod
    def get_by_department() -> List[dict]:
        return execute_query(
            """SELECT department, COUNT(*) as count, AVG(salary) as avg_salary
               FROM employees WHERE is_active=1 GROUP BY department ORDER BY count DESC"""
        )
