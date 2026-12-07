"""Low stock page."""
import streamlit as st
from ..services.inventory_service import InventoryService


def show_low_stock():
    st.title("⚠️ Low Stock")

    low = [i for i in InventoryService.get_all_inventory()
           if i['quantity_on_hand'] <= i['reorder_level']]
    if not low:
        st.success("No products at or below reorder level.")
        return

    st.dataframe([{
        "SKU": i['sku'],
        "Product": i['name'],
        "Category": i['category_name'] or "—",
        "On Hand": i['quantity_on_hand'],
        "Reorder Level": i['reorder_level'],
        "On Order": i['quantity_on_order'],
        "Suggested Order Qty": i['reorder_quantity'],
    } for i in low], use_container_width=True, hide_index=True)
