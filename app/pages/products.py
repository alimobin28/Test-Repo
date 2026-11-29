"""Products and Categories management pages."""
import streamlit as st
import pandas as pd
from ..services.product_service import ProductService, CategoryService
from ..services.stakeholder_service import SupplierService
from ..utils.formatting import format_currency, format_percent


def show_products():
    st.title("📦 Product Management")

    tab1, tab2 = st.tabs(["Product List", "Add/Edit Product"])

    with tab1:
        col1, col2 = st.columns([3, 1])
        with col1:
            search = st.text_input("🔍 Search products", placeholder="Name or SKU...")
        with col2:
            show_inactive = st.checkbox("Show Inactive")

        products = ProductService.get_all(active_only=not show_inactive, search=search)

        if products:
            df_data = []
            for p in products:
                df_data.append({
                    "ID": p.id,
                    "SKU": p.sku,
                    "Name": p.name,
                    "Category": p.category_name or "—",
                    "Supplier": p.supplier_name or "—",
                    "Cost": format_currency(p.cost_price),
                    "Price": format_currency(p.unit_price),
                    "Margin": format_percent(p.profit_margin),
                    "Stock": p.quantity_on_hand,
                    "Reorder@": p.reorder_level,
                    "Status": "🟢 Active" if p.is_active else "🔴 Inactive",
                })
            df = pd.DataFrame(df_data)
            st.dataframe(df.drop(columns=["ID"]), use_container_width=True, hide_index=True)

            # Edit/Deactivate
            st.subheader("Edit Product")
            prod_options = {f"{p.sku} - {p.name}": p.id for p in products}
            selected = st.selectbox("Select product to edit", list(prod_options.keys()))
            if selected:
                edit_product_form(prod_options[selected])
        else:
            st.info("No products found.")

    with tab2:
        add_product_form()


def add_product_form():
    st.subheader("➕ Add New Product")
    categories = CategoryService.get_all()
    suppliers = SupplierService.get_all()

    with st.form("add_product"):
        col1, col2 = st.columns(2)
        with col1:
            sku = st.text_input("SKU *", placeholder="e.g., ELEC-010")
            name = st.text_input("Product Name *")
            cat_id = st.selectbox("Category",
                                   ["None"] + [c.name for c in categories])
            unit_price = st.number_input("Unit Price *", min_value=0.0, step=0.01)
            reorder_level = st.number_input("Reorder Level", min_value=0, value=10)
        with col2:
            description = st.text_area("Description")
            sup_id = st.selectbox("Supplier",
                                   ["None"] + [s.name for s in suppliers])
            cost_price = st.number_input("Cost Price *", min_value=0.0, step=0.01)
            reorder_qty = st.number_input("Reorder Quantity", min_value=1, value=50)
            uom = st.selectbox("Unit of Measure", ["pcs", "box", "pack", "kg", "liter", "meter", "ream", "bottle"])

        if st.form_submit_button("Add Product", type="primary"):
            try:
                cat_obj = next((c for c in categories if c.name == cat_id), None)
                sup_obj = next((s for s in suppliers if s.name == sup_id), None)
                ProductService.create(
                    sku=sku.strip().upper(),
                    name=name.strip(),
                    description=description,
                    category_id=cat_obj.id if cat_obj else None,
                    supplier_id=sup_obj.id if sup_obj else None,
                    unit_price=unit_price,
                    cost_price=cost_price,
                    reorder_level=reorder_level,
                    reorder_quantity=reorder_qty,
                    unit_of_measure=uom
                )
                st.success(f"✅ Product '{name}' added successfully!")
                st.rerun()
            except ValueError as e:
                st.error(f"❌ {e}")


def edit_product_form(product_id: int):
    product = ProductService.get_by_id(product_id)
    if not product:
        return
    categories = CategoryService.get_all()
    suppliers = SupplierService.get_all()

    with st.form(f"edit_product_{product_id}"):
        col1, col2 = st.columns(2)
        with col1:
            st.text_input("SKU", value=product.sku, disabled=True)
            name = st.text_input("Name *", value=product.name)
            cat_names = ["None"] + [c.name for c in categories]
            current_cat = product.category_name or "None"
            cat_idx = cat_names.index(current_cat) if current_cat in cat_names else 0
            cat_id = st.selectbox("Category", cat_names, index=cat_idx)
            unit_price = st.number_input("Unit Price", value=product.unit_price, min_value=0.0, step=0.01)
            reorder_level = st.number_input("Reorder Level", value=product.reorder_level, min_value=0)
        with col2:
            description = st.text_area("Description", value=product.description or "")
            sup_names = ["None"] + [s.name for s in suppliers]
            current_sup = product.supplier_name or "None"
            sup_idx = sup_names.index(current_sup) if current_sup in sup_names else 0
            sup_id = st.selectbox("Supplier", sup_names, index=sup_idx)
            cost_price = st.number_input("Cost Price", value=product.cost_price, min_value=0.0, step=0.01)
            reorder_qty = st.number_input("Reorder Qty", value=product.reorder_quantity, min_value=1)
            uoms = ["pcs", "box", "pack", "kg", "liter", "meter", "ream", "bottle"]
            uom_idx = uoms.index(product.unit_of_measure) if product.unit_of_measure in uoms else 0
            uom = st.selectbox("UoM", uoms, index=uom_idx)

        col_save, col_del = st.columns(2)
        with col_save:
            if st.form_submit_button("💾 Save Changes", type="primary"):
                try:
                    cat_obj = next((c for c in categories if c.name == cat_id), None)
                    sup_obj = next((s for s in suppliers if s.name == sup_id), None)
                    ProductService.update(
                        product_id, name.strip(), description,
                        cat_obj.id if cat_obj else None,
                        sup_obj.id if sup_obj else None,
                        unit_price, cost_price, reorder_level, reorder_qty, uom
                    )
                    st.success("✅ Product updated!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ {e}")
        with col_del:
            if st.form_submit_button("🗑️ Deactivate", type="secondary"):
                ProductService.deactivate(product_id)
                st.warning("Product deactivated.")
                st.rerun()


def show_categories():
    st.title("🏷️ Category Management")

    tab1, tab2 = st.tabs(["Categories", "Add Category"])

    with tab1:
        cats = CategoryService.get_all()
        if cats:
            df_data = []
            for c in cats:
                df_data.append({
                    "ID": c.id,
                    "Name": c.name,
                    "Description": c.description or "—",
                    "Products": CategoryService.get_product_count(c.id),
                    "Status": "🟢 Active" if c.is_active else "🔴 Inactive",
                })
            st.dataframe(pd.DataFrame(df_data).drop(columns=["ID"]),
                         use_container_width=True, hide_index=True)
        else:
            st.info("No categories found.")

    with tab2:
        with st.form("add_category"):
            name = st.text_input("Category Name *")
            description = st.text_area("Description")
            if st.form_submit_button("Add Category", type="primary"):
                try:
                    CategoryService.create(name.strip(), description)
                    st.success(f"✅ Category '{name}' added!")
                    st.rerun()
                except ValueError as e:
                    st.error(f"❌ {e}")
