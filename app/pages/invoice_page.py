"""Invoice and Payment management page."""
import streamlit as st
import pandas as pd
from datetime import date
from ..services.invoice_service import InvoiceService
from ..utils.formatting import format_currency
from ..utils.session import get_current_user


def show_invoices():
    st.title("🧾 Invoice & Payment Management")

    tab1, tab2, tab3 = st.tabs(["All Invoices", "Record Payment", "Financial Summary"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            type_filter = st.selectbox("Invoice Type", ["All", "sales", "purchase"])
        with col2:
            status_filter = st.selectbox("Status", ["All", "unpaid", "partial", "paid"])

        invoices = InvoiceService.get_all(
            invoice_type=None if type_filter == "All" else type_filter,
            status=None if status_filter == "All" else status_filter
        )

        if invoices:
            df_data = []
            for inv in invoices:
                df_data.append({
                    "Invoice #": inv.invoice_number,
                    "Type": inv.invoice_type.capitalize(),
                    "Party": inv.party_name or "—",
                    "Date": inv.invoice_date,
                    "Due Date": inv.due_date,
                    "Total": format_currency(inv.total_amount),
                    "Paid": format_currency(inv.amount_paid),
                    "Balance": format_currency(inv.balance_due),
                    "Status": inv.status.upper(),
                    "⚠️ Overdue": "Yes" if inv.is_overdue else "No",
                })
            df = pd.DataFrame(df_data)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Invoice detail
            st.subheader("Invoice Details")
            inv_opts = {inv.invoice_number: inv.id for inv in invoices}
            selected = st.selectbox("Select Invoice", list(inv_opts.keys()))
            if selected:
                _show_invoice_detail(inv_opts[selected])
        else:
            st.info("No invoices found.")

        # Overdue
        overdue = InvoiceService.get_overdue_invoices()
        if overdue:
            st.warning(f"⚠️ {len(overdue)} overdue invoice(s)!")
            overdue_df = pd.DataFrame([{
                "Invoice #": inv.invoice_number,
                "Party": inv.party_name or "—",
                "Due Date": inv.due_date,
                "Balance Due": format_currency(inv.balance_due),
            } for inv in overdue])
            st.dataframe(overdue_df, use_container_width=True, hide_index=True)

    with tab2:
        _record_payment_form()

    with tab3:
        _show_financial_summary()


def _show_invoice_detail(inv_id: int):
    inv = InvoiceService.get_by_id(inv_id)
    if not inv:
        return

    col1, col2, col3 = st.columns(3)
    col1.info(f"**Party:** {inv.party_name or '—'}")
    col2.info(f"**Status:** {inv.status.upper()}")
    col3.info(f"**Balance:** {format_currency(inv.balance_due)}")

    # Payment history
    payments = InvoiceService.get_payments(inv_id)
    if payments:
        st.write("**Payment History:**")
        df = pd.DataFrame([{
            "Date": p.payment_date,
            "Amount": format_currency(p.amount),
            "Method": p.payment_method,
            "Reference": p.reference_number or "—",
        } for p in payments])
        st.dataframe(df, use_container_width=True, hide_index=True)


def _record_payment_form():
    st.subheader("Record Payment")
    invoices = InvoiceService.get_all(status=None)
    unpaid = [inv for inv in invoices if inv.status in ('unpaid', 'partial')]

    if not unpaid:
        st.info("No outstanding invoices to pay.")
        return

    with st.form("record_payment"):
        inv_opts = {f"{inv.invoice_number} - {inv.party_name or 'N/A'} ({format_currency(inv.balance_due)} due)": inv.id
                    for inv in unpaid}
        selected_inv = st.selectbox("Select Invoice *", list(inv_opts.keys()))

        col1, col2 = st.columns(2)
        with col1:
            payment_date = st.date_input("Payment Date", value=date.today())
            payment_method = st.selectbox("Payment Method",
                ["cash", "bank_transfer", "check", "credit_card", "online"])
        with col2:
            # Get selected invoice details
            if selected_inv:
                inv = InvoiceService.get_by_id(inv_opts[selected_inv])
                max_amount = inv.balance_due if inv else 0.0
                st.info(f"Balance Due: {format_currency(max_amount)}")
                amount = st.number_input("Amount *", min_value=0.01,
                                         max_value=float(max_amount), value=float(max_amount))
            else:
                amount = st.number_input("Amount *", min_value=0.01, value=0.01)
            reference = st.text_input("Reference Number")

        notes = st.text_area("Notes")

        if st.form_submit_button("💰 Record Payment", type="primary"):
            try:
                user = get_current_user()
                InvoiceService.record_payment(
                    invoice_id=inv_opts[selected_inv],
                    amount=amount,
                    payment_date=payment_date.isoformat(),
                    payment_method=payment_method,
                    reference_number=reference,
                    notes=notes,
                    created_by=user.id if user else None
                )
                st.success("✅ Payment recorded successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"❌ {e}")


def _show_financial_summary():
    st.subheader("Financial Summary")
    summary = InvoiceService.get_financial_summary()

    if summary:
        col1, col2 = st.columns(2)

        with col1:
            st.write("**📥 Accounts Receivable (Sales)**")
            st.metric("Total Invoiced", format_currency(summary.get('total_receivable', 0)))
            st.metric("Total Collected", format_currency(summary.get('total_received', 0)))
            st.metric("Outstanding", format_currency(summary.get('outstanding_receivable', 0)))

        with col2:
            st.write("**📤 Accounts Payable (Purchases)**")
            st.metric("Total Invoiced", format_currency(summary.get('total_payable', 0)))
            st.metric("Total Paid", format_currency(summary.get('total_paid', 0)))
            st.metric("Outstanding", format_currency(summary.get('outstanding_payable', 0)))

        st.divider()
        net_ar = (summary.get('outstanding_receivable', 0) or 0)
        net_ap = (summary.get('outstanding_payable', 0) or 0)
        net_position = net_ar - net_ap
        col = "🟢" if net_position >= 0 else "🔴"
        st.metric(f"{col} Net Cash Position (AR - AP)",
                  format_currency(net_position))
