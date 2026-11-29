"""Sales Order management page."""
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from ..services.sales_service import SalesService
from ..services.stakeholder_service import CustomerService
from ..services.product_service import ProductService
from ..services.inventory_service import InventoryService
from ..utils.formatting import format_currency
from ..utils.session import get_current_user


def show_sales_orders():
    st.title("🛍️ Sales Order Management")

    tab1, tab2 = st.tabs(["Order List", "Create Sales Order"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            status_filter = st.selectbox("Filter by status",
                ["All", "draft", "confirmed", "shipped", "delivered", "cancelled"])

        orders = SalesService.get_all(None if status_filter == "All" else status_filter)

        if orders:
            df_data = [{
                "SO Number": o.so_number,
                "Customer": o.customer_name or "—",
                "Order Date": o.order_date,
                "Required By": o.required_date or "—",
                "Status": o.status_badge,
                "Subtotal": format_currency(o.subtotal),
                "Discount": format_currency(o.discount_amount),
                "Tax": format_currency(o.tax_amount),
                "Total": format_currency(o.total_amount),
            } for o in orders]
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)

            st.subheader("Order Details & Actions")
            so_opts = {o.so_number: o.id for o in orders}
            selected = st.selectbox("Select SO", list(so_opts.keys()))
            if selected:
                _show_so_detail(so_opts[selected])
        else:
            st.info("No sales orders found.")

        # Stats
        stats = SalesService.get_stats()
        st.divider()
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Orders", stats.get('total_orders', 0))
        col2.metric("Draft", stats.get('draft_count', 0))
        col3.metric("Confirmed", stats.get('confirmed_count', 0))
        col4.metric("Revenue", format_currency(stats.get('total_revenue', 0)))

    with tab2:
        _create_so_form()


def _show_so_detail(so_id: int):
    so = SalesService.get_by_id(so_id)
    if not so:
        return

    col1, col2, col3 = st.columns(3)
    col1.info(f"**Customer:** {so.customer_name}")
    col2.info(f"**Status:** {so.status_badge}")
    col3.info(f"**Total:** {format_currency(so.total_amount)}")

    if so.items:
        df = pd.DataFrame([{
            "SKU": item.sku or "",
            "Product": item.product_name or "",
            "Ordered": item.quantity_ordered,
            "Shipped": item.quantity_shipped,
            "Unit Price": format_currency(item.unit_price),
            "Discount": f"{item.discount_percent}%",
            "Total": format_currency(item.total_price),
        } for item in so.items])
        st.dataframe(df, use_container_width=True, hide_index=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        if so.status == 'draft':
            if st.button("✅ Confirm Order", key=f"so_confirm_{so_id}"):
                try:
                    SalesService.confirm_order(so_id)
                    st.success("Order confirmed! Stock reserved.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    with col2:
        if so.status == 'confirmed':
            if st.button("🚚 Ship Order", key=f"so_ship_{so_id}"):
                try:
                    user = get_current_user()
                    SalesService.ship_order(so_id, created_by=user.id if user else None)
                    st.success("Order shipped! Inventory updated and invoice created.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    with col3:
        if so.status not in ('shipped', 'delivered', 'cancelled'):
            if st.button("❌ Cancel Order", key=f"so_cancel_{so_id}"):
                try:
                    SalesService.cancel_order(so_id)
                    st.warning("Order cancelled.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


def _create_so_form():
    st.subheader("Create New Sales Order")
    customers = CustomerService.get_all()
    products = ProductService.get_all()
    inventory = {item['id']: item['quantity_available'] for item in InventoryService.get_all_inventory()}

    if not customers:
        st.warning("No customers available. Please add customers first.")
        return

    with st.form("create_so"):
        col1, col2 = st.columns(2)
        with col1:
            cust_opts = {f"{c.customer_code} - {c.name}": c.id for c in customers}
            customer = st.selectbox("Customer *", list(cust_opts.keys()))
            order_date = st.date_input("Order Date", value=date.today())
        with col2:
            required_date = st.date_input("Required By", value=date.today() + timedelta(days=7))
            notes = st.text_area("Notes")

        st.subheader("Order Items")
        prod_opts = {f"{p.sku} - {p.name}": (p.id, p.unit_price) for p in products}

        items = []
        for i in range(5):
            col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
            with col1:
                prod = st.selectbox(f"Product {i+1}", ["—"] + list(prod_opts.keys()),
                                    key=f"so_prod_{i}")
            with col2:
                qty = st.number_input(f"Qty {i+1}", min_value=0, value=0, key=f"so_qty_{i}")
            with col3:
                if prod != "—" and prod in prod_opts:
                    default_price = prod_opts[prod][1]
                    avail = inventory.get(prod_opts[prod][0], 0)
                else:
                    default_price = 0.0
                    avail = 0
                price = st.number_input(f"Price {i+1}", min_value=0.0,
                                        value=float(default_price), key=f"so_price_{i}")
            with col4:
                disc = st.number_input(f"Disc% {i+1}", min_value=0.0, max_value=100.0,
                                       value=0.0, key=f"so_disc_{i}")

            if prod != "—" and qty > 0 and prod in prod_opts:
                prod_id = prod_opts[prod][0]
                avail = inventory.get(prod_id, 0)
                if qty > avail:
                    st.warning(f"⚠️ Only {avail} units available!")
                items.append({
                    'product_id': prod_id,
                    'quantity': qty,
                    'unit_price': price,
                    'discount': disc
                })

        if st.form_submit_button("Create Sales Order", type="primary"):
            if not items:
                st.error("Please add at least one item.")
            else:
                try:
                    user = get_current_user()
                    so_id = SalesService.create_order(
                        customer_id=cust_opts[customer],
                        order_date=order_date.isoformat(),
                        required_date=required_date.isoformat(),
                        notes=notes,
                        created_by=user.id if user else None,
                        items=items
                    )
                    st.success(f"✅ Sales Order created successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ {e}")
