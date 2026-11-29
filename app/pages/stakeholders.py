"""Supplier, Customer, and Employee pages."""
import streamlit as st
import pandas as pd
from ..services.stakeholder_service import SupplierService, CustomerService, EmployeeService
from ..utils.formatting import format_currency


def show_suppliers():
    st.title("🏭 Supplier Management")
    tab1, tab2 = st.tabs(["Supplier List", "Add Supplier"])

    with tab1:
        suppliers = SupplierService.get_all()
        if suppliers:
            df_data = [{"Code": s.supplier_code, "Name": s.name,
                        "Contact": s.contact_person or "—", "Email": s.email or "—",
                        "City": s.city or "—", "Country": s.country or "—",
                        "Terms (days)": s.payment_terms,
                        "Credit Limit": format_currency(s.credit_limit),
                        "Status": "🟢" if s.is_active else "🔴"} for s in suppliers]
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)

            st.subheader("Edit Supplier")
            opts = {f"{s.supplier_code} - {s.name}": s.id for s in suppliers}
            sel = st.selectbox("Select supplier", list(opts.keys()))
            if sel:
                _edit_supplier(opts[sel])
        else:
            st.info("No suppliers found.")

    with tab2:
        _add_supplier_form()


def _add_supplier_form():
    with st.form("add_supplier"):
        col1, col2 = st.columns(2)
        with col1:
            code = st.text_input("Supplier Code *")
            name = st.text_input("Name *")
            contact = st.text_input("Contact Person")
            email = st.text_input("Email")
        with col2:
            phone = st.text_input("Phone")
            city = st.text_input("City")
            country = st.text_input("Country", value="USA")
            terms = st.number_input("Payment Terms (days)", value=30, min_value=0)
            credit = st.number_input("Credit Limit", value=0.0, min_value=0.0)
        address = st.text_input("Address")
        if st.form_submit_button("Add Supplier", type="primary"):
            try:
                SupplierService.create(code.strip().upper(), name, contact, email,
                                       phone, address, city, country, terms, credit)
                st.success(f"✅ Supplier '{name}' added!")
                st.rerun()
            except ValueError as e:
                st.error(f"❌ {e}")


def _edit_supplier(sup_id: int):
    s = SupplierService.get_by_id(sup_id)
    if not s:
        return
    with st.form(f"edit_sup_{sup_id}"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Name *", value=s.name)
            contact = st.text_input("Contact", value=s.contact_person or "")
            email = st.text_input("Email", value=s.email or "")
            city = st.text_input("City", value=s.city or "")
        with col2:
            phone = st.text_input("Phone", value=s.phone or "")
            country = st.text_input("Country", value=s.country or "")
            terms = st.number_input("Payment Terms", value=s.payment_terms, min_value=0)
            credit = st.number_input("Credit Limit", value=s.credit_limit, min_value=0.0)
        address = st.text_input("Address", value=s.address or "")
        if st.form_submit_button("💾 Save", type="primary"):
            SupplierService.update(sup_id, name, contact, email, phone,
                                   address, city, country, terms, credit)
            st.success("✅ Supplier updated!")
            st.rerun()


def show_customers():
    st.title("👥 Customer Management")
    tab1, tab2 = st.tabs(["Customer List", "Add Customer"])

    with tab1:
        customers = CustomerService.get_all()
        if customers:
            df_data = [{"Code": c.customer_code, "Name": c.name,
                        "Contact": c.contact_person or "—", "Email": c.email or "—",
                        "City": c.city or "—",
                        "Credit Limit": format_currency(c.credit_limit),
                        "Outstanding": format_currency(c.outstanding_balance),
                        "Available": format_currency(c.available_credit),
                        "Status": "🟢" if c.is_active else "🔴"} for c in customers]
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)

            st.subheader("Edit Customer")
            opts = {f"{c.customer_code} - {c.name}": c.id for c in customers}
            sel = st.selectbox("Select customer", list(opts.keys()))
            if sel:
                _edit_customer(opts[sel])
        else:
            st.info("No customers found.")

    with tab2:
        _add_customer_form()


def _add_customer_form():
    with st.form("add_customer"):
        col1, col2 = st.columns(2)
        with col1:
            code = st.text_input("Customer Code *")
            name = st.text_input("Name *")
            contact = st.text_input("Contact Person")
            email = st.text_input("Email")
        with col2:
            phone = st.text_input("Phone")
            city = st.text_input("City")
            country = st.text_input("Country", value="USA")
            credit = st.number_input("Credit Limit", value=10000.0, min_value=0.0)
        address = st.text_input("Address")
        if st.form_submit_button("Add Customer", type="primary"):
            try:
                CustomerService.create(code.strip().upper(), name, contact, email,
                                       phone, address, city, country, credit)
                st.success(f"✅ Customer '{name}' added!")
                st.rerun()
            except ValueError as e:
                st.error(f"❌ {e}")


def _edit_customer(cust_id: int):
    c = CustomerService.get_by_id(cust_id)
    if not c:
        return
    with st.form(f"edit_cust_{cust_id}"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Name *", value=c.name)
            contact = st.text_input("Contact", value=c.contact_person or "")
            email = st.text_input("Email", value=c.email or "")
        with col2:
            phone = st.text_input("Phone", value=c.phone or "")
            city = st.text_input("City", value=c.city or "")
            country = st.text_input("Country", value=c.country or "")
            credit = st.number_input("Credit Limit", value=c.credit_limit, min_value=0.0)
        address = st.text_input("Address", value=c.address or "")
        if st.form_submit_button("💾 Save", type="primary"):
            CustomerService.update(cust_id, name, contact, email, phone,
                                   address, city, country, credit)
            st.success("✅ Customer updated!")
            st.rerun()


def show_employees():
    st.title("👤 Employee Management")
    tab1, tab2 = st.tabs(["Employee List", "Add Employee"])

    with tab1:
        employees = EmployeeService.get_all()
        if employees:
            df_data = [{"Code": e.employee_code, "Name": e.full_name,
                        "Dept": e.department or "—", "Position": e.position or "—",
                        "Hire Date": e.hire_date or "—",
                        "Salary": format_currency(e.salary),
                        "Status": "🟢" if e.is_active else "🔴"} for e in employees]
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)

            # Department summary
            st.subheader("Department Summary")
            dept_data = EmployeeService.get_by_department()
            if dept_data:
                df2 = pd.DataFrame([{
                    "Department": d['department'] or "—",
                    "Employees": d['count'],
                    "Avg Salary": format_currency(d['avg_salary'] or 0)
                } for d in dept_data])
                st.dataframe(df2, use_container_width=True, hide_index=True)
        else:
            st.info("No employees found.")

    with tab2:
        with st.form("add_emp"):
            col1, col2 = st.columns(2)
            with col1:
                code = st.text_input("Employee Code *")
                fname = st.text_input("First Name *")
                lname = st.text_input("Last Name *")
                email = st.text_input("Email")
                phone = st.text_input("Phone")
            with col2:
                dept = st.selectbox("Department",
                    ["Management", "Sales", "Warehouse", "Finance", "IT", "HR", "Operations"])
                position = st.text_input("Position")
                hire_date = st.date_input("Hire Date")
                salary = st.number_input("Salary", value=50000.0, min_value=0.0)

            if st.form_submit_button("Add Employee", type="primary"):
                try:
                    EmployeeService.create(
                        code.strip().upper(), fname, lname, email, phone,
                        dept, position, hire_date.isoformat(), salary
                    )
                    st.success(f"✅ Employee '{fname} {lname}' added!")
                    st.rerun()
                except ValueError as e:
                    st.error(f"❌ {e}")
