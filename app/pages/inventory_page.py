"""Inventory management page."""
import streamlit as st
import pandas as pd
from ..services.inventory_service import InventoryService
from ..services.product_service import ProductService
from ..utils.formatting import format_currency
from ..utils.session import get_current_user


def show_inventory():
    st.title("📋 Inventory Management")

    tab1, tab2, tab3 = st.tabs(["Stock Levels", "Stock Adjustment", "Movement History"])

    with tab1:
        inventory = InventoryService.get_all_inventory()
        if inventory:
            df_data = []
            for item in inventory:
                status = "🔴 Low Stock" if item['quantity_on_hand'] <= item['reorder_level'] else "🟢 OK"
                df_data.append({
                    "SKU": item['sku'],
                    "Product": item['name'],
                    "Category": item['category_name'] or "—",
                    "On Hand": item['quantity_on_hand'],
                    "Reserved": item['quantity_reserved'],
                    "Available": item['quantity_available'],
                    "On Order": item['quantity_on_order'],
                    "Reorder@": item['reorder_level'],
                    "UoM": item['unit_of_measure'],
                    "Stock Value": format_currency(item['stock_value'] or 0),
                    "Status": status,
                })
            df = pd.DataFrame(df_data)

            # Filter options
            col1, col2 = st.columns(2)
            with col1:
                filter_status = st.selectbox("Filter by status",
                    ["All", "Low Stock Only", "In Stock Only"])
            with col2:
                filter_cat = st.selectbox("Filter by category",
                    ["All"] + list(set(r['category_name'] or "—" for r in inventory)))

            if filter_status == "Low Stock Only":
                df = df[df["Status"] == "🔴 Low Stock"]
            elif filter_status == "In Stock Only":
                df = df[df["Status"] == "🟢 OK"]
            if filter_cat != "All":
                df = df[df["Category"] == filter_cat]

            st.dataframe(df, use_container_width=True, hide_index=True)

            # Summary
            summary = InventoryService.get_stock_value_summary()
            if summary:
                st.divider()
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total Products", summary.get('total_products', 0))
                col2.metric("Total Units", f"{summary.get('total_units', 0):,}")
                col3.metric("Cost Value", format_currency(summary.get('total_cost_value', 0)))
                col4.metric("Retail Value", format_currency(summary.get('total_retail_value', 0)))
        else:
            st.info("No inventory data available.")

    with tab2:
        st.subheader("Manual Stock Adjustment")
        products = ProductService.get_all()

        with st.form("stock_adjustment"):
            col1, col2 = st.columns(2)
            with col1:
                prod_opts = {f"{p.sku} - {p.name}": p.id for p in products}
                selected_prod = st.selectbox("Select Product *", list(prod_opts.keys()))
                adj_type = st.selectbox("Adjustment Type",
                    ["Add Stock (IN)", "Remove Stock (OUT)", "Adjustment"])
                quantity = st.number_input("Quantity *", min_value=1, value=1)
            with col2:
                notes = st.text_area("Notes / Reason *", placeholder="e.g., Physical count adjustment")

            if products and selected_prod:
                prod = ProductService.get_by_id(prod_opts[selected_prod])
                if prod:
                    st.info(f"Current stock: **{prod.quantity_on_hand}** {prod.unit_of_measure}")

            if st.form_submit_button("Apply Adjustment", type="primary"):
                if not notes.strip():
                    st.error("Please provide a reason for the adjustment.")
                else:
                    try:
                        prod_id = prod_opts[selected_prod]
                        user = get_current_user()

                        if "IN" in adj_type:
                            movement_type = InventoryService.MOVEMENT_IN
                            qty = quantity
                        elif "OUT" in adj_type:
                            movement_type = InventoryService.MOVEMENT_OUT
                            qty = -quantity
                        else:
                            movement_type = InventoryService.MOVEMENT_ADJUSTMENT
                            qty = quantity

                        InventoryService.adjust_stock(
                            prod_id, qty, movement_type,
                            notes=notes.strip(),
                            created_by=user.id if user else None
                        )
                        st.success(f"✅ Stock adjusted by {quantity} units!")
                        st.rerun()
                    except ValueError as e:
                        st.error(f"❌ {e}")

    with tab3:
        st.subheader("Stock Movement History")

        products = ProductService.get_all()
        col1, col2 = st.columns(2)
        with col1:
            prod_opts = {"All Products": None}
            prod_opts.update({f"{p.sku} - {p.name}": p.id for p in products})
            filter_prod = st.selectbox("Filter by product", list(prod_opts.keys()))
        with col2:
            limit = st.select_slider("Records to show", [25, 50, 100, 200], value=50)

        movements = InventoryService.get_stock_movements(
            product_id=prod_opts.get(filter_prod),
            limit=limit
        )
        if movements:
            df_data = [{
                "Date": m.created_at[:10] if m.created_at else "",
                "Product": m.product_name or "",
                "Type": m.movement_type,
                "Quantity": m.quantity,
                "Reference": f"{m.reference_type or ''} #{m.reference_id or ''}".strip(),
                "Notes": m.notes or ""
            } for m in movements]
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)
        else:
            st.info("No movements found.")
