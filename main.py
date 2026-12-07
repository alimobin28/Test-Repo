"""
Enterprise Inventory and Order Management System (EIMS)
Main Streamlit Application Entry Point
"""
import streamlit as st
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database.schema import create_schema
from app.services.auth_service import AuthService
from app.utils.session import (
    get_current_user, set_current_user, is_authenticated,
    clear_session, has_permission
)


def initialize_database():
    """Ensure database schema exists."""
    try:
        create_schema()
    except Exception as e:
        st.error(f"Database initialization error: {e}")


def show_login():
    """Display login form."""
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.title("🏭 EIMS")
        st.subheader("Enterprise Inventory & Order Management")
        st.divider()

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter username")
            password = st.text_input("Password", type="password", placeholder="Enter password")
            submit = st.form_submit_button("🔐 Login", type="primary", use_container_width=True)

            if submit:
                if not username or not password:
                    st.error("Please enter both username and password.")
                else:
                    user = AuthService.authenticate(username.strip(), password)
                    if user:
                        set_current_user(user)
                        st.success(f"Welcome, {user.username}!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid username or password.")

        st.divider()
        st.caption("Default credentials: admin / Admin@123")
        st.caption("Run `python scripts/seed_data.py` to initialize sample data.")


def show_sidebar(user):
    """Display navigation sidebar."""
    with st.sidebar:
        st.write(f"👤 **{user.username}**")
        st.caption(f"Role: {user.role_name or 'Unknown'}")
        st.divider()

        st.subheader("Navigation")

        pages = {
            "📊 Dashboard": "dashboard",
            "📦 Products": "products",
            "🏷️ Categories": "categories",
            "🏭 Suppliers": "suppliers",
            "👥 Customers": "customers",
            "👤 Employees": "employees",
            "📋 Inventory": "inventory",
            "⚠️ Low Stock": "low_stock",
            "🛒 Purchase Orders": "purchases",
            "🛍️ Sales Orders": "sales",
            "🧾 Invoices & Payments": "invoices",
            "📈 Reports": "reports",
            "🙍 My Profile": "profile",
        }

        # Admin-only
        if user.role_name == 'admin':
            pages["🔐 User Management"] = "users"

        if 'current_page' not in st.session_state:
            st.session_state['current_page'] = 'dashboard'

        for label, page_key in pages.items():
            if st.button(label, key=f"nav_{page_key}",
                         use_container_width=True,
                         type="primary" if st.session_state.get('current_page') == page_key else "secondary"):
                st.session_state['current_page'] = page_key
                st.rerun()

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            clear_session()
            st.rerun()


def show_page(page_key: str):
    """Route to the correct page."""
    if page_key == "dashboard":
        from app.pages.dashboard import show_dashboard
        show_dashboard()
    elif page_key == "products":
        from app.pages.products import show_products
        show_products()
    elif page_key == "categories":
        from app.pages.products import show_categories
        show_categories()
    elif page_key == "suppliers":
        from app.pages.stakeholders import show_suppliers
        show_suppliers()
    elif page_key == "customers":
        from app.pages.stakeholders import show_customers
        show_customers()
    elif page_key == "employees":
        from app.pages.stakeholders import show_employees
        show_employees()
    elif page_key == "inventory":
        from app.pages.inventory_page import show_inventory
        show_inventory()
    elif page_key == "low_stock":
        from app.pages.low_stock_page import show_low_stock
        show_low_stock()
    elif page_key == "purchases":
        from app.pages.purchase_page import show_purchase_orders
        show_purchase_orders()
    elif page_key == "sales":
        from app.pages.sales_page import show_sales_orders
        show_sales_orders()
    elif page_key == "invoices":
        from app.pages.invoice_page import show_invoices
        show_invoices()
    elif page_key == "reports":
        from app.pages.reports_page import show_reports
        show_reports()
    elif page_key == "profile":
        from app.pages.profile_page import show_profile
        show_profile()
    elif page_key == "users":
        from app.pages.users_page import show_users
        show_users()
    else:
        st.error(f"Page '{page_key}' not found.")


def main():
    st.set_page_config(
        page_title="EIMS - Enterprise Inventory Management",
        page_icon="🏭",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Initialize DB
    initialize_database()

    # Custom CSS
    st.markdown("""
    <style>
        .stButton > button { border-radius: 6px; }
        .metric-container { background: #f0f2f6; padding: 1rem; border-radius: 8px; }
        div[data-testid="stSidebarNav"] { display: none; }
        .stDataFrame { border-radius: 8px; }
    </style>
    """, unsafe_allow_html=True)

    if not is_authenticated():
        show_login()
    else:
        user = get_current_user()
        show_sidebar(user)
        current_page = st.session_state.get('current_page', 'dashboard')
        show_page(current_page)


if __name__ == "__main__":
    main()
