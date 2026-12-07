# Project Documentation

## Overview

The Enterprise Inventory and Order Management System (EIMS) is a Python web application built with Streamlit and SQLite. It manages products, stock, suppliers, customers, employees, purchase orders, sales orders, invoices, payments, and reports.

## Structure

| Path | Purpose |
|------|---------|
| `main.py` | Entry point: login, sidebar navigation, page routing |
| `app/models/` | Dataclasses for users, products, stakeholders, and orders |
| `app/services/` | Business logic and database operations |
| `app/pages/` | Streamlit screens |
| `app/database/` | SQLite connection and 15-table schema |
| `app/utils/` | Session handling and display formatting |
| `scripts/seed_data.py` | Loads sample data |
| `tests/` | Pytest tests for the service layer |
| `.codegraph/owners.yaml` | Code ownership and restricted paths |

Pages call services, and services read and write the database, stored at `data/inventory.db`.

## Core Workflows

- **Purchasing:** draft, confirm, receive. Receiving goods increases stock and creates an invoice.
- **Sales:** draft, confirm, ship. Confirming reserves stock; shipping deducts it and creates an invoice.
- **Payments:** recording a full or partial payment updates the invoice status.

## Setup

Requires Python 3.9 or higher.

```bash
pip install -r requirements.txt
python scripts/seed_data.py
streamlit run main.py
```

Open `http://localhost:8501`. Sample login accounts are listed in `README.md`.

## Testing

```bash
pytest tests/ -v
```

## Security Notes

- Passwords are hashed with SHA-256 using one fixed salt. Use bcrypt or Argon2 before production.
- Roles define permissions, but pages do not call the permission checks. Only the User Management menu entry is restricted to administrators.
- Change the default passwords before deployment.
