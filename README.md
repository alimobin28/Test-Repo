# Enterprise Inventory and Order Management System (EIMS)

A complete, production-grade **Enterprise Inventory and Order Management System** built entirely in Python with Streamlit. Features 12 interconnected business modules with real-world workflows, OOP architecture, SQLite database, and comprehensive automated tests.

---

## 🚀 Features

| Module | Description |
|--------|-------------|
| 🔐 **User Authentication & Role Management** | Login, role-based access, permission system |
| 👤 **Employee Management** | Full employee records, departments, salary tracking |
| 📦 **Product Management** | SKU-based product catalog with pricing and margins |
| 🏷️ **Category Management** | Hierarchical product categories |
| 🏭 **Supplier Management** | Supplier records, credit limits, payment terms |
| 👥 **Customer Management** | Customer records, credit tracking, outstanding balances |
| 📋 **Inventory & Stock Management** | Real-time stock levels, reservations, movements |
| 🛒 **Purchase Order Management** | Full PO lifecycle: draft → confirm → receive |
| 🛍️ **Sales Order Management** | Full SO lifecycle: draft → confirm → ship |
| 🔄 **Automatic Stock Updates** | Stock auto-adjusted on PO receipt and SO shipment |
| 🧾 **Invoice & Payment Management** | Auto-invoicing, payment recording, AR/AP tracking |
| 📊 **Reports & Transaction History** | Sales, purchases, inventory, P&L, customer history |

---

## 🏗️ Architecture

```
enterprise-inventory-management-system/
├── main.py                        # Streamlit app entry point
├── requirements.txt
├── README.md
├── app/
│   ├── database/
│   │   ├── connection.py          # DB connection management
│   │   └── schema.py              # Table definitions (SQLite)
│   ├── models/                    # OOP data models
│   │   ├── base.py                # Abstract BaseModel
│   │   ├── user.py                # User, Role
│   │   ├── product.py             # Product, Category, Inventory, StockMovement
│   │   ├── stakeholder.py         # Supplier, Customer, Employee
│   │   └── order.py               # PurchaseOrder, SalesOrder, Invoice, Payment
│   ├── services/                  # Business logic layer
│   │   ├── auth_service.py        # Authentication & authorization
│   │   ├── product_service.py     # Product & category CRUD
│   │   ├── stakeholder_service.py # Supplier, customer, employee CRUD
│   │   ├── inventory_service.py   # Stock management
│   │   ├── purchase_service.py    # Purchase order workflows
│   │   ├── sales_service.py       # Sales order workflows
│   │   ├── invoice_service.py     # Invoice & payment management
│   │   └── report_service.py      # Analytics & reports
│   ├── pages/                     # Streamlit UI pages
│   │   ├── dashboard.py
│   │   ├── products.py
│   │   ├── stakeholders.py
│   │   ├── inventory_page.py
│   │   ├── purchase_page.py
│   │   ├── sales_page.py
│   │   ├── invoice_page.py
│   │   ├── reports_page.py
│   │   └── users_page.py
│   └── utils/
│       ├── session.py             # Streamlit session management
│       └── formatting.py         # Display utilities
├── scripts/
│   └── seed_data.py               # Database initialization & sample data
├── data/                          # SQLite database (auto-created)
└── tests/
    ├── conftest.py                # Pytest fixtures
    ├── test_auth.py
    ├── test_products.py
    ├── test_inventory.py
    ├── test_orders.py
    ├── test_invoices.py
    └── test_stakeholders.py
```

---

## 📋 Prerequisites

- Python 3.9 or higher
- pip

---

## ⚡ Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/enterprise-inventory-management-system.git
cd enterprise-inventory-management-system
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv
source venv/bin/activate       # Linux/Mac
# OR
venv\Scripts\activate          # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize Database with Sample Data

```bash
python scripts/seed_data.py
```

This creates the SQLite database and loads:
- 5 user roles and accounts
- 6 employees across departments
- 6 categories, 18 products
- 5 suppliers, 6 customers
- Sample purchase and sales orders with stock movements

### 5. Run the Application

```bash
streamlit run main.py
```

Open your browser to: **http://localhost:8501**

---

## 🔑 Default Login Credentials

| Username | Password | Role |
|----------|----------|------|
| `admin` | `Admin@123` | System Administrator (full access) |
| `john.manager` | `Manager@123` | Inventory Manager |
| `sarah.sales` | `Sales@123` | Sales Representative |
| `mike.warehouse` | `Warehouse@123` | Warehouse Staff |
| `lisa.accountant` | `Account@123` | Accountant |

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/test_orders.py -v

# Run specific test class
pytest tests/test_auth.py::TestUserManagement -v
```

---

## 💼 Business Workflows

### Purchase Workflow
```
Create PO (Draft) → Confirm PO → Receive Goods
     ↓                  ↓              ↓
  Items added    On-Order qty up   Stock increased
                                   Invoice created
```

### Sales Workflow
```
Create SO (Draft) → Confirm SO → Ship Order
      ↓                 ↓            ↓
  Stock checked    Stock Reserved   Stock deducted
                                    Invoice created
                                    Customer balance updated
```

### Payment Workflow
```
Invoice Created → Record Payment → Status Updated
(unpaid)         (partial/full)   (partial/paid)
                                   Customer AR updated
```

---

## 🗄️ Database Schema

The system uses **SQLite** with 15 related tables:

- `roles`, `users` — Authentication
- `employees` — HR records
- `categories`, `products` — Product catalog
- `suppliers`, `customers` — Stakeholders
- `inventory`, `stock_movements` — Stock tracking
- `purchase_orders`, `purchase_order_items` — Procurement
- `sales_orders`, `sales_order_items` — Sales
- `invoices`, `payments` — Finance

All tables use foreign keys for referential integrity.

---

## 🏛️ OOP Design Principles

| Principle | Implementation |
|-----------|----------------|
| **Abstraction** | `BaseModel` abstract class with `from_dict()` and `validate()` |
| **Encapsulation** | Models contain only data; services contain business logic |
| **Inheritance** | `AuditMixin`, models inherit from `BaseModel` |
| **Polymorphism** | Each model overrides `from_dict()` and `validate()` |
| **Separation of Concerns** | Models / Services / Database / UI layers are distinct |

---

## 🔒 Security Features

- Password hashing with SHA-256
- Role-based access control (RBAC) with granular permissions
- Session management via Streamlit session state
- No credentials stored in plain text

---

## 📄 License

MIT License — see LICENSE file for details.
