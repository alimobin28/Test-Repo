"""User management page (admin only)."""
import streamlit as st
import pandas as pd
from ..services.auth_service import AuthService
from ..utils.session import get_current_user


def show_users():
    st.title("🔐 User & Role Management")

    user = get_current_user()
    if not user or user.role_name != 'admin':
        st.error("⛔ Access denied. Admin role required.")
        return

    tab1, tab2, tab3 = st.tabs(["Users", "Add User", "Roles"])

    with tab1:
        users = AuthService.get_all_users()
        if users:
            df_data = [{
                "Username": u.username,
                "Email": u.email,
                "Role": u.role_name or "—",
                "Status": "🟢 Active" if u.is_active else "🔴 Inactive",
                "Last Login": (u.last_login or "Never")[:19] if u.last_login else "Never",
                "Created": (u.created_at or "")[:10],
            } for u in users]
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)

            # Edit user
            st.subheader("Edit User")
            usr_opts = {u.username: u.id for u in users}
            selected = st.selectbox("Select user", list(usr_opts.keys()))
            if selected and selected != user.username:
                _edit_user_form(usr_opts[selected])
            elif selected == user.username:
                st.info("Cannot edit your own account here. Use password change below.")
        st.divider()
        _change_password_form(user.id)

    with tab2:
        _add_user_form()

    with tab3:
        _show_roles()


def _add_user_form():
    roles = AuthService.get_all_roles()
    with st.form("add_user"):
        col1, col2 = st.columns(2)
        with col1:
            username = st.text_input("Username *")
            email = st.text_input("Email *")
        with col2:
            role_opts = {r.name: r.id for r in roles}
            role = st.selectbox("Role *", list(role_opts.keys()))
            password = st.text_input("Password *", type="password")
            confirm = st.text_input("Confirm Password *", type="password")

        if st.form_submit_button("Create User", type="primary"):
            if password != confirm:
                st.error("Passwords do not match!")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters.")
            else:
                try:
                    AuthService.create_user(username.strip(), email.strip(),
                                            password, role_opts[role])
                    st.success(f"✅ User '{username}' created!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ {e}")


def _edit_user_form(user_id: int):
    target = AuthService.get_user_by_id(user_id)
    if not target:
        return
    roles = AuthService.get_all_roles()
    role_opts = {r.name: r.id for r in roles}
    role_names = list(role_opts.keys())
    current_role_idx = role_names.index(target.role_name) if target.role_name in role_names else 0

    with st.form(f"edit_user_{user_id}"):
        col1, col2 = st.columns(2)
        with col1:
            st.text_input("Username", value=target.username, disabled=True)
            email = st.text_input("Email", value=target.email)
        with col2:
            role = st.selectbox("Role", role_names, index=current_role_idx)
            is_active = st.checkbox("Active", value=bool(target.is_active))

        if st.form_submit_button("💾 Update User", type="primary"):
            AuthService.update_user(user_id, email, role_opts[role], int(is_active))
            st.success("✅ User updated!")
            st.rerun()


def _change_password_form(user_id: int):
    st.subheader("Change Password")
    with st.form("change_pwd"):
        new_pwd = st.text_input("New Password", type="password")
        confirm = st.text_input("Confirm New Password", type="password")
        if st.form_submit_button("Change Password"):
            if new_pwd != confirm:
                st.error("Passwords don't match!")
            elif len(new_pwd) < 6:
                st.error("Password must be at least 6 characters.")
            else:
                AuthService.change_password(user_id, new_pwd)
                st.success("✅ Password changed successfully!")


def _show_roles():
    st.subheader("Roles & Permissions")
    roles = AuthService.get_all_roles()
    for role in roles:
        with st.expander(f"🔑 {role.name.upper()} - {role.description}"):
            if role.permissions:
                if "all" in role.permissions:
                    st.write("✅ **Full Access (all permissions)**")
                else:
                    for perm in sorted(role.permissions):
                        st.write(f"• {perm}")
            else:
                st.write("No permissions assigned.")
