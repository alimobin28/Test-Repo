"""Purchase Order management page."""
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from ..services.purchase_service import PurchaseService
from ..services.stakeholder_service import SupplierService
from ..services.product_service import ProductService
from ..utils.formatting import format_currency
from ..utils.session import get_current_user


def show_purchase_orders():
    st.title("🛒 Purchase Order Management")

    tab1, tab2, tab3 = st.tabs(["Order List", "Create Purchase Order", "Receive Goods"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            status_filter = st.selectbox("Filter by status",
                ["All", "draft", "confirmed", "received", "cancelled"])

        orders = PurchaseService.get_all(None if status_filter == "All" else status_filter)

        if orders:
            df_data = [{
                "PO Number": o.po_number,
                "Supplier": o.supplier_name or "—",
                "Order Date": o.order_date,
                "Expected": o.expected_date or "—",
                "Status": o.status_badge,
                "Total": format_currency(o.total_amount),
            } for o in orders]
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)

            # View/action on individual order
            st.subheader("Order Details")
            po_opts = {o.po_number: o.id for o in orders}
            selected = st.selectbox("Select PO", list(po_opts.keys()))
            if selected:
                _show_po_detail(po_opts[selected])
        else:
            st.info("No purchase orders found.")

        # Stats
        stats = PurchaseService.get_stats()
        st.divider()
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Orders", stats.get('total_orders', 0))
        col2.metric("Draft", stats.get('draft_count', 0))
        col3.metric("Confirmed", stats.get('confirmed_count', 0))
        col4.metric("Total Received", format_currency(stats.get('total_received_value', 0)))

    with tab2:
        _create_po_form()

    with tab3:
        _receive_goods_form()


def _show_po_detail(po_id: int):
    po = PurchaseService.get_by_id(po_id)
    if not po:
        return

    col1, col2, col3 = st.columns(3)
    col1.info(f"**Supplier:** {po.supplier_name}")
    col2.info(f"**Status:** {po.status_badge}")
    col3.info(f"**Total:** {format_currency(po.total_amount)}")

    if po.items:
        df = pd.DataFrame([{
            "SKU": item.sku or "",
            "Product": item.product_name or "",
            "Ordered": item.quantity_ordered,
            "Received": item.quantity_received,
            "Unit Cost": format_currency(item.unit_cost),
            "Total": format_currency(item.total_cost),
        } for item in po.items])
        st.dataframe(df, use_container_width=True, hide_index=True)

    # Actions
    col1, col2, col3 = st.columns(3)
    with col1:
        if po.status == 'draft':
            if st.button("✅ Confirm Order", key=f"confirm_{po_id}"):
                try:
                    PurchaseService.confirm_order(po_id)
                    st.success("Order confirmed!")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    with col2:
        if po.status not in ('received', 'cancelled'):
            if st.button("❌ Cancel Order", key=f"cancel_{po_id}"):
                try:
                    PurchaseService.cancel_order(po_id)
                    st.warning("Order cancelled.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


def _create_po_form():
    st.subheader("Create New Purchase Order")
    suppliers = SupplierService.get_all()
    products = ProductService.get_all()

    if not suppliers:
        st.warning("No suppliers available. Please add suppliers first.")
        return

    with st.form("create_po"):
        col1, col2 = st.columns(2)
        with col1:
            sup_opts = {s.name: s.id for s in suppliers}
            supplier = st.selectbox("Supplier *", list(sup_opts.keys()))
            order_date = st.date_input("Order Date", value=date.today())
        with col2:
            expected_date = st.date_input("Expected Date", value=date.today() + timedelta(days=14))
            notes = st.text_area("Notes")

        st.subheader("Order Items")
        prod_opts = {f"{p.sku} - {p.name}": (p.id, p.cost_price) for p in products}

        items = []
        for i in range(5):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                prod = st.selectbox(f"Product {i+1}", ["—"] + list(prod_opts.keys()),
                                    key=f"po_prod_{i}")
            with col2:
                qty = st.number_input(f"Qty {i+1}", min_value=0, value=0, key=f"po_qty_{i}")
            with col3:
                if prod != "—" and prod in prod_opts:
                    default_cost = prod_opts[prod][1]
                else:
                    default_cost = 0.0
                cost = st.number_input(f"Unit Cost {i+1}", min_value=0.0,
                                       value=float(default_cost), key=f"po_cost_{i}")

            if prod != "—" and qty > 0 and prod in prod_opts:
                items.append({
                    'product_id': prod_opts[prod][0],
                    'quantity': qty,
                    'unit_cost': cost
                })

        if st.form_submit_button("Create Purchase Order", type="primary"):
            if not items:
                st.error("Please add at least one item.")
            else:
                try:
                    user = get_current_user()
                    po_id = PurchaseService.create_order(
                        supplier_id=sup_opts[supplier],
                        order_date=order_date.isoformat(),
                        expected_date=expected_date.isoformat(),
                        notes=notes,
                        created_by=user.id if user else None,
                        items=items
                    )
                    st.success(f"✅ Purchase Order created successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ {e}")


def _receive_goods_form():
    st.subheader("Receive Goods")
    orders = PurchaseService.get_all('confirmed')

    if not orders:
        st.info("No confirmed purchase orders ready for receiving.")
        return

    po_opts = {f"{o.po_number} - {o.supplier_name}": o.id for o in orders}
    selected = st.selectbox("Select Confirmed PO", list(po_opts.keys()))

    if selected:
        po = PurchaseService.get_by_id(po_opts[selected])
        if po and po.items:
            st.write(f"**Supplier:** {po.supplier_name} | **Expected:** {po.expected_date}")

            received_items = []
            with st.form("receive_goods"):
                for item in po.items:
                    remaining = item.quantity_ordered - item.quantity_received
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        st.write(f"**{item.product_name}** ({item.sku})")
                    with col2:
                        st.caption(f"Ordered: {item.quantity_ordered}, Received: {item.quantity_received}")
                    with col3:
                        qty = st.number_input(
                            f"Receive now", min_value=0, max_value=remaining,
                            value=remaining, key=f"recv_{item.id}"
                        )
                    if qty > 0:
                        received_items.append({
                            'po_item_id': item.id,
                            'quantity_received': qty
                        })

                if st.form_submit_button("📦 Receive Goods & Update Stock", type="primary"):
                    try:
                        user = get_current_user()
                        PurchaseService.receive_order(
                            po.id, received_items,
                            created_by=user.id if user else None
                        )
                        st.success("✅ Goods received! Inventory updated and invoice created.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ {e}")
