"""Dashboard page."""
import streamlit as st
from ..services.report_service import ReportService
from ..services.product_service import ProductService
from ..services.inventory_service import InventoryService
from ..utils.formatting import format_currency, format_number


def show_dashboard():
    st.title("📊 Dashboard")

    data = ReportService.get_dashboard_summary()
    sales = data.get('sales', {})
    purchases = data.get('purchases', {})
    inventory = data.get('inventory', {})
    customers = data.get('customers', {})
    suppliers = data.get('suppliers', {})
    invoices = data.get('invoices', {})

    # KPI Row 1
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("💰 Total Revenue",
                  format_currency(sales.get('revenue', 0)),
                  help="Revenue from shipped/delivered orders")
    with col2:
        st.metric("🛒 Pending Orders",
                  format_number(sales.get('pending_orders', 0)),
                  help="Sales orders pending processing")
    with col3:
        st.metric("👥 Customers",
                  format_number(customers.get('total', 0)))
    with col4:
        st.metric("🏭 Suppliers",
                  format_number(suppliers.get('total', 0)))

    st.divider()

    # KPI Row 2
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📦 Total Products",
                  format_number(inventory.get('total_products', 0)))
    with col2:
        low_stock = inventory.get('low_stock_count', 0)
        st.metric("⚠️ Low Stock Items", format_number(low_stock),
                  delta=f"-{low_stock} need reorder" if low_stock else None,
                  delta_color="inverse")
    with col3:
        ar = invoices.get('outstanding_ar', 0) or 0
        st.metric("💳 Outstanding Receivable", format_currency(ar))
    with col4:
        ap = invoices.get('outstanding_ap', 0) or 0
        st.metric("💸 Outstanding Payable", format_currency(ap))

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("⚠️ Low Stock Alerts")
        low_stock_products = ProductService.get_low_stock_products()
        if low_stock_products:
            for p in low_stock_products[:8]:
                with st.container():
                    c1, c2, c3 = st.columns([3, 1, 1])
                    with c1:
                        st.write(f"**{p.name}**")
                    with c2:
                        st.write(f"Stock: **{p.quantity_on_hand}**")
                    with c3:
                        st.caption(f"Min: {p.reorder_level}")
                    st.divider()
        else:
            st.success("✅ All products are well-stocked!")

    with col2:
        st.subheader("📈 Top Selling Products")
        from ..services.sales_service import SalesService
        top = SalesService.get_top_products(5)
        if top:
            for i, item in enumerate(top, 1):
                st.write(f"**{i}. {item['name']}**")
                col_a, col_b = st.columns(2)
                col_a.caption(f"Sold: {format_number(item['total_sold'])} units")
                col_b.caption(f"Revenue: {format_currency(item['total_revenue'])}")
        else:
            st.info("No sales data available yet.")

    st.divider()

    # Recent stock movements
    st.subheader("🔄 Recent Stock Movements")
    movements = InventoryService.get_stock_movements(limit=10)
    if movements:
        import pandas as pd
        mov_data = []
        for m in movements:
            mov_data.append({
                "Date": m.created_at[:10] if m.created_at else "",
                "Product": m.product_name or "",
                "Type": m.movement_type,
                "Qty": m.quantity,
                "Reference": f"{m.reference_type or ''} #{m.reference_id or ''}",
                "Notes": m.notes or ""
            })
        df = pd.DataFrame(mov_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No stock movements recorded yet.")
