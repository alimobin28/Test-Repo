"""Tests for supplier, customer, and employee services."""
import pytest
from app.services.stakeholder_service import SupplierService, CustomerService, EmployeeService


class TestSupplierService:
    def test_create_supplier(self, test_db):
        sid = SupplierService.create(
            "SUP-TEST-001", "Test Supplier", "Contact Person",
            "email@test.com", "555-0001", "123 Supplier St",
            "Test City", "USA", 30, 50000.0
        )
        assert sid > 0

    def test_get_supplier_by_id(self, test_db):
        sid = SupplierService.create(
            "SUP-TEST-002", "Get Test Supplier", "", "", "", "", "", "", 30, 0
        )
        s = SupplierService.get_by_id(sid)
        assert s is not None
        assert s.name == "Get Test Supplier"

    def test_get_all_suppliers(self, test_db):
        SupplierService.create("S001", "Sup A", "", "", "", "", "", "", 30, 0)
        SupplierService.create("S002", "Sup B", "", "", "", "", "", "", 30, 0)
        suppliers = SupplierService.get_all()
        assert len(suppliers) >= 2

    def test_duplicate_code_raises(self, test_db):
        SupplierService.create("DUP-001", "First Supplier", "", "", "", "", "", "", 30, 0)
        with pytest.raises(ValueError, match="already exists"):
            SupplierService.create("DUP-001", "Second Supplier", "", "", "", "", "", "", 30, 0)

    def test_update_supplier(self, test_db):
        sid = SupplierService.create("UPD-001", "Original", "Old Contact",
                                     "", "", "", "", "", 30, 0)
        SupplierService.update(sid, "Updated Name", "New Contact", "", "", "", "", "", 45, 100000)
        s = SupplierService.get_by_id(sid)
        assert s.name == "Updated Name"
        assert s.payment_terms == 45

    def test_deactivate_supplier(self, test_db):
        sid = SupplierService.create("DEA-001", "Deactivate Me", "", "", "", "", "", "", 30, 0)
        SupplierService.deactivate(sid)
        active = SupplierService.get_all(active_only=True)
        active_codes = [s.supplier_code for s in active]
        assert "DEA-001" not in active_codes


class TestCustomerService:
    def test_create_customer(self, test_db):
        cid = CustomerService.create(
            "CUST-TEST-001", "Test Customer", "Contact",
            "email@test.com", "555-0001", "123 Customer St",
            "Test City", "USA", 25000.0
        )
        assert cid > 0

    def test_customer_available_credit(self, test_db):
        cid = CustomerService.create(
            "CUST-CR-001", "Credit Test", "", "", "", "", "", "", 10000.0
        )
        CustomerService.update_balance(cid, 3000.0)
        c = CustomerService.get_by_id(cid)
        assert c.available_credit == pytest.approx(7000.0, abs=0.01)

    def test_duplicate_customer_code_raises(self, test_db):
        CustomerService.create("DUP-C001", "First", "", "", "", "", "", "", 0)
        with pytest.raises(ValueError, match="already exists"):
            CustomerService.create("DUP-C001", "Second", "", "", "", "", "", "", 0)

    def test_update_customer(self, test_db):
        cid = CustomerService.create("UPD-C001", "Original", "", "", "", "", "", "", 5000)
        CustomerService.update(cid, "Updated Customer", "New Contact", "", "", "", "", "", 15000)
        c = CustomerService.get_by_id(cid)
        assert c.name == "Updated Customer"
        assert c.credit_limit == 15000


class TestEmployeeService:
    def test_create_employee(self, test_db):
        eid = EmployeeService.create(
            "EMP-TEST-001", "John", "Doe", "john@test.com",
            "555-0001", "Sales", "Representative", "2023-01-15", 55000.0
        )
        assert eid > 0

    def test_employee_full_name(self, test_db):
        eid = EmployeeService.create(
            "EMP-TEST-002", "Jane", "Smith", "", "", "", "", "2023-01-01", 60000
        )
        emp = EmployeeService.get_by_id(eid)
        assert emp.full_name == "Jane Smith"

    def test_get_all_employees(self, test_db):
        EmployeeService.create("E001", "Alice", "A", "alice@test.com", "", "Sales", "", "2023-01-01", 50000)
        EmployeeService.create("E002", "Bob", "B", "bob@test.com", "", "IT", "", "2023-01-01", 60000)
        employees = EmployeeService.get_all()
        assert len(employees) >= 2

    def test_duplicate_code_raises(self, test_db):
        EmployeeService.create("ECODE-001", "One", "Person", "", "", "", "", "2023-01-01", 0)
        with pytest.raises(ValueError, match="already exists"):
            EmployeeService.create("ECODE-001", "Two", "Person", "", "", "", "", "2023-01-01", 0)

    def test_deactivate_employee(self, test_db):
        eid = EmployeeService.create("DEA-E001", "Deact", "Me", "", "", "", "", "2023-01-01", 0)
        EmployeeService.deactivate(eid)
        active = EmployeeService.get_all(active_only=True)
        active_codes = [e.employee_code for e in active]
        assert "DEA-E001" not in active_codes

    def test_department_summary(self, test_db):
        EmployeeService.create("DEPT-001", "Alice", "X", "alice@dept.com", "", "Engineering", "", "2023-01-01", 80000)
        EmployeeService.create("DEPT-002", "Bob", "Y", "bob@dept.com", "", "Engineering", "", "2023-01-01", 90000)
        EmployeeService.create("DEPT-003", "Carol", "Z", "carol@dept.com", "", "Sales", "", "2023-01-01", 60000)
        summary = EmployeeService.get_by_department()
        dept_map = {r['department']: r for r in summary}
        assert 'Engineering' in dept_map
        assert dept_map['Engineering']['count'] == 2
