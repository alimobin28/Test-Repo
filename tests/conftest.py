"""Test configuration and fixtures."""
import pytest
import os
import sys
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(scope="function")
def test_db(tmp_path, monkeypatch):
    """Create a fresh test database for each test."""
    db_file = tmp_path / "test_inventory.db"

    # Patch the DB path
    import app.database.connection as conn_module
    monkeypatch.setattr(conn_module, 'DB_PATH', db_file)

    # Create schema
    from app.database.schema import create_schema
    create_schema()

    yield db_file

    # Cleanup handled by tmp_path fixture


@pytest.fixture(scope="function")
def seeded_db(test_db):
    """Database with basic seed data."""
    from app.services.auth_service import AuthService
    from app.services.product_service import CategoryService, ProductService
    from app.services.stakeholder_service import SupplierService, CustomerService, EmployeeService

    # Roles
    admin_role_id = AuthService.create_role("admin", "Admin", ["all"])
    manager_role_id = AuthService.create_role("manager", "Manager", ["products.read", "inventory.read"])

    # Users
    admin_id = AuthService.create_user("testadmin", "admin@test.com", "Admin@123", admin_role_id)
    mgr_id = AuthService.create_user("testmanager", "mgr@test.com", "Manager@123", manager_role_id)

    # Categories
    cat_id = CategoryService.create("Electronics", "Electronic products")
    cat2_id = CategoryService.create("Furniture", "Furniture items")

    # Suppliers
    sup_id = SupplierService.create(
        "TEST-SUP-001", "Test Supplier Co", "John Doe",
        "john@testsup.com", "555-0001", "123 Supplier St",
        "Test City", "USA", 30, 50000.0
    )

    # Customers
    cust_id = CustomerService.create(
        "TEST-CUST-001", "Test Customer Inc", "Jane Smith",
        "jane@testcust.com", "555-0002", "456 Customer Ave",
        "Customer City", "USA", 25000.0
    )

    # Products
    prod1_id = ProductService.create(
        sku="TEST-001", name="Test Laptop", description="A test laptop",
        category_id=cat_id, supplier_id=sup_id,
        unit_price=999.99, cost_price=600.00,
        reorder_level=5, reorder_quantity=20, unit_of_measure="pcs"
    )
    prod2_id = ProductService.create(
        sku="TEST-002", name="Test Mouse", description="A test mouse",
        category_id=cat_id, supplier_id=sup_id,
        unit_price=29.99, cost_price=12.00,
        reorder_level=10, reorder_quantity=50, unit_of_measure="pcs"
    )
    prod3_id = ProductService.create(
        sku="TEST-003", name="Test Desk", description="A test desk",
        category_id=cat2_id, supplier_id=sup_id,
        unit_price=499.99, cost_price=250.00,
        reorder_level=3, reorder_quantity=10, unit_of_measure="pcs"
    )

    # Add initial stock
    from app.services.inventory_service import InventoryService
    InventoryService.adjust_stock(prod1_id, 50, InventoryService.MOVEMENT_IN, notes="Initial")
    InventoryService.adjust_stock(prod2_id, 100, InventoryService.MOVEMENT_IN, notes="Initial")
    InventoryService.adjust_stock(prod3_id, 20, InventoryService.MOVEMENT_IN, notes="Initial")

    return {
        'admin_role_id': admin_role_id,
        'manager_role_id': manager_role_id,
        'admin_id': admin_id,
        'mgr_id': mgr_id,
        'cat_id': cat_id,
        'cat2_id': cat2_id,
        'sup_id': sup_id,
        'cust_id': cust_id,
        'prod1_id': prod1_id,
        'prod2_id': prod2_id,
        'prod3_id': prod3_id,
    }
