"""Reports page."""
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from ..services.report_service import ReportService
from ..services.stakeholder_service import CustomerService, SupplierService
from ..utils.formatting import format_currency, format_percent


def show_reports():
    st.title("📊 Reports & Analytics")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Sales Report", "Purchase Report", "Inventory Report",
        "P&L Summary", "Transaction History"
    ])

    with tab1:
        st.subheader("Sales Report")
        col1, col2 = st.columns(2)
        with col1:
            start = st.date_input("From", value=date.today() - timedelta(days=90), key="sales_start")
        with col2:
            end = st.date_input("To", value=date.today(), key="sales_end")

        data = ReportService.get_sales_report(start.isoformat(), end.isoformat())
        if data:
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True, hide_index=True)

            total_rev = sum(r['total_amount'] or 0 for r in data)
            total_disc = sum(r['discount_amount'] or 0 for r in data)
            total_tax = sum(r['tax_amount'] or 0 for r in data)
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Orders", len(data))
            col2.metric("Revenue", format_currency(total_rev))
            col3.metric("Discounts", format_currency(total_disc))
            col4.metric("Tax Collected", format_currency(total_tax))

            # Monthly trend
            from ..services.sales_service import SalesService
            monthly = SalesService.get_monthly_sales()
            if monthly:
                st.subheader("Monthly Sales Trend")
                df_m = pd.DataFrame(monthly)
                st.bar_chart(df_m.set_index('month')['revenue'])
        else:
            st.info("No sales data for selected period.")

    with tab2:
        st.subheader("Purchase Report")
        col1, col2 = st.columns(2)
        with col1:
            start = st.date_input("From", value=date.today() - timedelta(days=90), key="pur_start")
        with col2:
            end = st.date_input("To", value=date.today(), key="pur_end")

        data = ReportService.get_purchase_report(start.isoformat(), end.isoformat())
        if data:
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True, hide_index=True)
            total = sum(r['total_amount'] or 0 for r in data)
            col1, col2 = st.columns(2)
            col1.metric("Orders", len(data))
            col2.metric("Total Spent", format_currency(total))
        else:
            st.info("No purchase data for selected period.")

    with tab3:
        st.subheader("Inventory Report")
        data = ReportService.get_inventory_report()
        if data:
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Summary
            total_cost = sum(r['cost_value'] or 0 for r in data)
            total_retail = sum(r['retail_value'] or 0 for r in data)
            low_stock = sum(1 for r in data if r['stock_status'] == 'Low Stock')

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total SKUs", len(data))
            col2.metric("Low Stock Items", low_stock)
            col3.metric("Cost Value", format_currency(total_cost))
            col4.metric("Retail Value", format_currency(total_retail))
        else:
            st.info("No inventory data.")

    with tab4:
        st.subheader("Profit & Loss Summary")
        col1, col2 = st.columns(2)
        with col1:
            start = st.date_input("From", value=date.today() - timedelta(days=365), key="pl_start")
        with col2:
            end = st.date_input("To", value=date.today(), key="pl_end")

        pl = ReportService.get_profit_loss_report(start.isoformat(), end.isoformat())

        col1, col2 = st.columns(2)
        with col1:
            st.metric("💰 Revenue", format_currency(pl.get('revenue', 0)))
            st.metric("📦 COGS", format_currency(pl.get('cogs', 0)))
        with col2:
            st.metric("💵 Gross Profit", format_currency(pl.get('gross_profit', 0)))
            st.metric("📈 Gross Margin", format_percent(pl.get('gross_margin_pct', 0)))

        # Visual
        if pl.get('revenue', 0) > 0:
            chart_data = pd.DataFrame({
                'Value': [pl['revenue'], pl['cogs'], pl['gross_profit']],
            }, index=['Revenue', 'COGS', 'Gross Profit'])
            st.bar_chart(chart_data)

        # Customer and supplier summaries
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Top Customers by Revenue")
            cust_data = ReportService.get_customer_report()
            if cust_data:
                df = pd.DataFrame([{
                    "Customer": r['name'],
                    "Orders": r['total_orders'],
                    "Revenue": format_currency(r['total_purchases']),
                } for r in cust_data[:5]])
                st.dataframe(df, use_container_width=True, hide_index=True)
        with col2:
            st.subheader("Top Suppliers by Spend")
            sup_data = ReportService.get_supplier_report()
            if sup_data:
                df = pd.DataFrame([{
                    "Supplier": r['name'],
                    "Orders": r['total_orders'],
                    "Spend": format_currency(r['total_purchases']),
                } for r in sup_data[:5]])
                st.dataframe(df, use_container_width=True, hide_index=True)

    with tab5:
        st.subheader("Transaction History")
        entity_type = st.radio("View history for", ["Customer", "Supplier"], horizontal=True)

        if entity_type == "Customer":
            customers = CustomerService.get_all()
            if customers:
                opts = {f"{c.customer_code} - {c.name}": c.id for c in customers}
                selected = st.selectbox("Select Customer", list(opts.keys()))
                if selected:
                    history = ReportService.get_transaction_history('customer', opts[selected])
                    if history:
                        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
                    else:
                        st.info("No transactions found.")
        else:
            suppliers = SupplierService.get_all()
            if suppliers:
                opts = {f"{s.supplier_code} - {s.name}": s.id for s in suppliers}
                selected = st.selectbox("Select Supplier", list(opts.keys()))
                if selected:
                    history = ReportService.get_transaction_history('supplier', opts[selected])
                    if history:
                        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
                    else:
                        st.info("No transactions found.")
