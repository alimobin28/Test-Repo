"""Database initialization and sample data seeding."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database.schema import create_schema
from app.services.auth_service import AuthService
from app.services.product_service import ProductService, CategoryService
from app.services.stakeholder_service import SupplierService, CustomerService, EmployeeService
from app.services.inventory_service import InventoryService
from app.services.purchase_service import PurchaseService
from app.services.sales_service import SalesService
from datetime import date, timedelta


def seed_roles():
    print("Creating roles...")
    roles = [
        ("admin", "System Administrator", ["all"]),
        ("manager", "Inventory Manager", [
            "products.read", "products.write",
            "orders.read", "orders.write",
            "inventory.read", "inventory.write",
            "reports.read", "suppliers.read", "customers.read"
        ]),
        ("sales", "Sales Representative", [
            "products.read", "customers.read", "customers.write",
            "orders.read", "orders.write", "invoices.read"
        ]),
        ("warehouse", "Warehouse Staff", [
            "products.read", "inventory.read", "inventory.write",
            "orders.read"
        ]),
        ("accountant", "Accountant", [
            "invoices.read", "invoices.write",
            "payments.read", "payments.write",
            "reports.read"
        ]),
    ]
    role_ids = {}
    for name, desc, perms in roles:
        try:
            rid = AuthService.create_role(name, desc, perms)
            role_ids[name] = rid
        except Exception as e:
            # May already exist
            existing = [r for r in AuthService.get_all_roles() if r.name == name]
            if existing:
                role_ids[name] = existing[0].id
    return role_ids


def seed_users(role_ids):
    print("Creating users...")
    users = [
        ("admin", "admin@eims.com", "Admin@123", "admin"),
        ("john.manager", "john@eims.com", "Manager@123", "manager"),
        ("sarah.sales", "sarah@eims.com", "Sales@123", "sales"),
        ("mike.warehouse", "mike@eims.com", "Warehouse@123", "warehouse"),
        ("lisa.accountant", "lisa@eims.com", "Account@123", "accountant"),
    ]
    user_ids = {}
    for username, email, password, role in users:
        try:
            uid = AuthService.create_user(username, email, password, role_ids[role])
            user_ids[username] = uid
        except Exception:
            existing = AuthService.get_user_by_username(username)
            if existing:
                user_ids[username] = existing.id
    return user_ids


def seed_employees(user_ids):
    print("Creating employees...")
    employees = [
        ("EMP-001", "John", "Smith", "john@eims.com", "+1-555-0101",
         "Management", "Inventory Manager", "2020-01-15", 85000, user_ids.get("john.manager")),
        ("EMP-002", "Sarah", "Johnson", "sarah@eims.com", "+1-555-0102",
         "Sales", "Sales Representative", "2021-03-01", 65000, user_ids.get("sarah.sales")),
        ("EMP-003", "Mike", "Davis", "mike@eims.com", "+1-555-0103",
         "Warehouse", "Warehouse Staff", "2019-06-15", 55000, user_ids.get("mike.warehouse")),
        ("EMP-004", "Lisa", "Wilson", "lisa@eims.com", "+1-555-0104",
         "Finance", "Accountant", "2020-09-01", 75000, user_ids.get("lisa.accountant")),
        ("EMP-005", "Robert", "Brown", "robert@eims.com", "+1-555-0105",
         "Sales", "Sales Representative", "2022-01-10", 62000, None),
        ("EMP-006", "Emily", "Taylor", "emily@eims.com", "+1-555-0106",
         "Warehouse", "Warehouse Lead", "2018-11-20", 60000, None),
    ]
    for emp in employees:
        try:
            EmployeeService.create(*emp)
        except Exception:
            pass


def seed_categories():
    print("Creating categories...")
    categories = [
        ("Electronics", "Electronic devices and components"),
        ("Office Supplies", "Office stationery and supplies"),
        ("Furniture", "Office and home furniture"),
        ("IT Equipment", "Computers, servers, and networking"),
        ("Safety Equipment", "Personal protective equipment"),
        ("Cleaning Supplies", "Cleaning and sanitation products"),
    ]
    cat_ids = {}
    for name, desc in categories:
        try:
            cid = CategoryService.create(name, desc)
            cat_ids[name] = cid
        except Exception:
            existing = [c for c in CategoryService.get_all() if c.name == name]
            if existing:
                cat_ids[name] = existing[0].id
    return cat_ids


def seed_suppliers():
    print("Creating suppliers...")
    suppliers = [
        ("SUP-001", "TechCorp Solutions", "Alex Chen", "alex@techcorp.com",
         "+1-800-TECHCORP", "123 Tech Ave", "San Francisco", "USA", 30, 100000),
        ("SUP-002", "Office Essentials Ltd", "Maria Garcia", "maria@offessentials.com",
         "+1-800-OFFICE", "456 Supply Blvd", "Chicago", "USA", 45, 50000),
        ("SUP-003", "Furniture World Inc", "James Lee", "james@furworld.com",
         "+1-800-FURNITUR", "789 Furniture Lane", "Atlanta", "USA", 60, 75000),
        ("SUP-004", "Global Safety Corp", "Anna Smith", "anna@globalsafety.com",
         "+1-800-SAFETY", "321 Safety Road", "Houston", "USA", 30, 30000),
        ("SUP-005", "CleanTech Industries", "Peter Wang", "peter@cleantech.com",
         "+1-800-CLEAN", "654 Clean Street", "Seattle", "USA", 15, 20000),
    ]
    sup_ids = {}
    for s in suppliers:
        try:
            sid = SupplierService.create(*s)
            sup_ids[s[0]] = sid
        except Exception:
            existing = [x for x in SupplierService.get_all() if x.supplier_code == s[0]]
            if existing:
                sup_ids[s[0]] = existing[0].id
    return sup_ids


def seed_customers():
    print("Creating customers...")
    customers = [
        ("CUST-001", "Acme Corporation", "Tom Hardy", "tom@acme.com",
         "+1-555-1001", "100 Acme Way", "New York", "USA", 50000),
        ("CUST-002", "Globex Systems", "Lucy Liu", "lucy@globex.com",
         "+1-555-1002", "200 Globex Rd", "Boston", "USA", 75000),
        ("CUST-003", "Initech Industries", "Bill Lumbergh", "bill@initech.com",
         "+1-555-1003", "300 Initech Dr", "Austin", "USA", 30000),
        ("CUST-004", "Umbrella Corp", "Albert Wesker", "albert@umbrella.com",
         "+1-555-1004", "400 Umbrella Blvd", "Raccoon City", "USA", 100000),
        ("CUST-005", "Wayne Enterprises", "Bruce Wayne", "bruce@wayne.com",
         "+1-555-1005", "1 Wayne Manor", "Gotham", "USA", 500000),
        ("CUST-006", "Stark Industries", "Tony Stark", "tony@stark.com",
         "+1-555-1006", "1 Malibu Point", "Malibu", "USA", 250000),
    ]
    for c in customers:
        try:
            CustomerService.create(*c)
        except Exception:
            pass


def seed_products(cat_ids, sup_ids):
    print("Creating products...")
    products = [
        ("ELEC-001", "Laptop Pro 15", "High-performance business laptop",
         cat_ids.get("Electronics"), sup_ids.get("SUP-001"), 1299.99, 850.00, 5, 20, "pcs"),
        ("ELEC-002", "Wireless Mouse", "Ergonomic wireless mouse",
         cat_ids.get("Electronics"), sup_ids.get("SUP-001"), 49.99, 22.00, 20, 100, "pcs"),
        ("ELEC-003", "USB-C Hub 7-in-1", "Multi-port USB hub",
         cat_ids.get("Electronics"), sup_ids.get("SUP-001"), 79.99, 35.00, 15, 50, "pcs"),
        ("ELEC-004", "Monitor 27 4K", "4K professional monitor",
         cat_ids.get("Electronics"), sup_ids.get("SUP-001"), 599.99, 380.00, 5, 15, "pcs"),
        ("ELEC-005", "Mechanical Keyboard", "Backlit mechanical keyboard",
         cat_ids.get("Electronics"), sup_ids.get("SUP-001"), 149.99, 70.00, 10, 40, "pcs"),
        ("OFFC-001", "Copy Paper A4", "80gsm copy paper, 500 sheets",
         cat_ids.get("Office Supplies"), sup_ids.get("SUP-002"), 12.99, 6.00, 50, 200, "ream"),
        ("OFFC-002", "Ballpoint Pens Box", "Box of 50 blue ballpoint pens",
         cat_ids.get("Office Supplies"), sup_ids.get("SUP-002"), 15.99, 7.00, 30, 100, "box"),
        ("OFFC-003", "Stapler Heavy Duty", "Heavy duty stapler",
         cat_ids.get("Office Supplies"), sup_ids.get("SUP-002"), 29.99, 12.00, 10, 30, "pcs"),
        ("OFFC-004", "File Folders A4", "Pack of 50 A4 file folders",
         cat_ids.get("Office Supplies"), sup_ids.get("SUP-002"), 18.99, 8.00, 20, 80, "pack"),
        ("FURN-001", "Executive Desk", "Large executive office desk",
         cat_ids.get("Furniture"), sup_ids.get("SUP-003"), 899.99, 450.00, 3, 10, "pcs"),
        ("FURN-002", "Ergonomic Chair", "Adjustable ergonomic office chair",
         cat_ids.get("Furniture"), sup_ids.get("SUP-003"), 549.99, 280.00, 5, 15, "pcs"),
        ("FURN-003", "Filing Cabinet 4-Drawer", "Steel filing cabinet",
         cat_ids.get("Furniture"), sup_ids.get("SUP-003"), 399.99, 190.00, 3, 10, "pcs"),
        ("IT-001", "Network Switch 24-Port", "Managed network switch",
         cat_ids.get("IT Equipment"), sup_ids.get("SUP-001"), 349.99, 180.00, 3, 10, "pcs"),
        ("IT-002", "Wireless Access Point", "Enterprise WiFi access point",
         cat_ids.get("IT Equipment"), sup_ids.get("SUP-001"), 249.99, 130.00, 5, 15, "pcs"),
        ("SAFE-001", "Hard Hat", "ANSI-approved safety hard hat",
         cat_ids.get("Safety Equipment"), sup_ids.get("SUP-004"), 24.99, 10.00, 20, 50, "pcs"),
        ("SAFE-002", "Safety Vest Hi-Vis", "High visibility safety vest",
         cat_ids.get("Safety Equipment"), sup_ids.get("SUP-004"), 19.99, 8.00, 25, 75, "pcs"),
        ("CLEN-001", "Multi-Surface Cleaner 5L", "Commercial multi-surface cleaner",
         cat_ids.get("Cleaning Supplies"), sup_ids.get("SUP-005"), 34.99, 14.00, 20, 60, "bottle"),
        ("CLEN-002", "Microfibre Cloths Pack", "Pack of 20 microfibre cloths",
         cat_ids.get("Cleaning Supplies"), sup_ids.get("SUP-005"), 22.99, 9.00, 15, 50, "pack"),
    ]

    prod_ids = {}
    for p in products:
        try:
            pid = ProductService.create(*p)
            prod_ids[p[0]] = pid
        except Exception:
            existing = ProductService.get_by_sku(p[0])
            if existing:
                prod_ids[p[0]] = existing.id

    # Set initial stock levels
    initial_stock = {
        "ELEC-001": 25, "ELEC-002": 150, "ELEC-003": 80, "ELEC-004": 15, "ELEC-005": 60,
        "OFFC-001": 300, "OFFC-002": 120, "OFFC-003": 45, "OFFC-004": 90,
        "FURN-001": 8, "FURN-002": 20, "FURN-003": 12,
        "IT-001": 10, "IT-002": 18,
        "SAFE-001": 75, "SAFE-002": 100,
        "CLEN-001": 55, "CLEN-002": 70,
    }
    for sku, qty in initial_stock.items():
        if sku in prod_ids:
            try:
                InventoryService.adjust_stock(
                    prod_ids[sku], qty,
                    InventoryService.MOVEMENT_IN,
                    notes="Initial stock", created_by=1
                )
            except Exception:
                pass

    return prod_ids


def seed_purchase_orders(sup_ids, prod_ids):
    print("Creating sample purchase orders...")
    today = date.today()

    # Confirmed purchase order
    try:
        po1_id = PurchaseService.create_order(
            supplier_id=sup_ids.get("SUP-001"),
            order_date=(today - timedelta(days=20)).isoformat(),
            expected_date=(today - timedelta(days=5)).isoformat(),
            notes="Regular stock replenishment",
            created_by=1,
            items=[
                {'product_id': prod_ids.get("ELEC-001"), 'quantity': 10, 'unit_cost': 850.00},
                {'product_id': prod_ids.get("ELEC-002"), 'quantity': 50, 'unit_cost': 22.00},
                {'product_id': prod_ids.get("ELEC-003"), 'quantity': 30, 'unit_cost': 35.00},
            ]
        )
        PurchaseService.confirm_order(po1_id)
        PurchaseService.receive_order(po1_id, [
            {'po_item_id': 1, 'quantity_received': 10},
            {'po_item_id': 2, 'quantity_received': 50},
            {'po_item_id': 3, 'quantity_received': 30},
        ], created_by=1)
    except Exception as e:
        print(f"  PO1 note: {e}")

    # Pending purchase order
    try:
        po2_id = PurchaseService.create_order(
            supplier_id=sup_ids.get("SUP-002"),
            order_date=(today - timedelta(days=5)).isoformat(),
            expected_date=(today + timedelta(days=10)).isoformat(),
            notes="Office supplies reorder",
            created_by=1,
            items=[
                {'product_id': prod_ids.get("OFFC-001"), 'quantity': 100, 'unit_cost': 6.00},
                {'product_id': prod_ids.get("OFFC-002"), 'quantity': 50, 'unit_cost': 7.00},
            ]
        )
        PurchaseService.confirm_order(po2_id)
    except Exception as e:
        print(f"  PO2 note: {e}")


def seed_sales_orders(prod_ids):
    print("Creating sample sales orders...")
    today = date.today()
    customers = CustomerService.get_all()
    if not customers:
        return

    cust1_id = customers[0].id
    cust2_id = customers[1].id if len(customers) > 1 else customers[0].id

    # Shipped order
    try:
        so1_id = SalesService.create_order(
            customer_id=cust1_id,
            order_date=(today - timedelta(days=15)).isoformat(),
            required_date=(today - timedelta(days=5)).isoformat(),
            notes="Urgent delivery required",
            created_by=1,
            items=[
                {'product_id': prod_ids.get("ELEC-001"), 'quantity': 3,
                 'unit_price': 1299.99, 'discount': 5},
                {'product_id': prod_ids.get("ELEC-002"), 'quantity': 10,
                 'unit_price': 49.99, 'discount': 0},
            ]
        )
        SalesService.confirm_order(so1_id)
        SalesService.ship_order(so1_id, created_by=1)
    except Exception as e:
        print(f"  SO1 note: {e}")

    # Confirmed order (not yet shipped)
    try:
        so2_id = SalesService.create_order(
            customer_id=cust2_id,
            order_date=today.isoformat(),
            required_date=(today + timedelta(days=7)).isoformat(),
            notes="Standard delivery",
            created_by=1,
            items=[
                {'product_id': prod_ids.get("FURN-001"), 'quantity': 2,
                 'unit_price': 899.99, 'discount': 10},
                {'product_id': prod_ids.get("FURN-002"), 'quantity': 4,
                 'unit_price': 549.99, 'discount': 5},
            ]
        )
        SalesService.confirm_order(so2_id)
    except Exception as e:
        print(f"  SO2 note: {e}")

    # Draft order
    try:
        so3_id = SalesService.create_order(
            customer_id=cust1_id,
            order_date=today.isoformat(),
            required_date=(today + timedelta(days=14)).isoformat(),
            notes="IT equipment order",
            created_by=1,
            items=[
                {'product_id': prod_ids.get("IT-001"), 'quantity': 2,
                 'unit_price': 349.99, 'discount': 0},
                {'product_id': prod_ids.get("ELEC-004"), 'quantity': 3,
                 'unit_price': 599.99, 'discount': 0},
            ]
        )
    except Exception as e:
        print(f"  SO3 note: {e}")


def main():
    print("=" * 60)
    print("EIMS Database Initialization & Seeding")
    print("=" * 60)

    print("\nCreating database schema...")
    create_schema()

    role_ids = seed_roles()
    user_ids = seed_users(role_ids)
    seed_employees(user_ids)
    cat_ids = seed_categories()
    sup_ids = seed_suppliers()
    seed_customers()
    prod_ids = seed_products(cat_ids, sup_ids)
    seed_purchase_orders(sup_ids, prod_ids)
    seed_sales_orders(prod_ids)

    print("\n" + "=" * 60)
    print("✅ Database seeding complete!")
    print("\nDefault login credentials:")
    print("  Admin:     admin / Admin@123")
    print("  Manager:   john.manager / Manager@123")
    print("  Sales:     sarah.sales / Sales@123")
    print("  Warehouse: mike.warehouse / Warehouse@123")
    print("  Accountant: lisa.accountant / Account@123")
    print("=" * 60)


if __name__ == "__main__":
    main()
