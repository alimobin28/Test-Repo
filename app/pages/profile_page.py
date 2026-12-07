"""My profile page."""
import streamlit as st
from ..utils.session import get_current_user, require_auth


def show_profile():
    require_auth()
    user = get_current_user()

    st.title("🙍 My Profile")
    # Listed field by field so password_hash is never displayed.
    st.text_input("Username", user.username, disabled=True)
    st.text_input("Email", user.email, disabled=True)
    st.text_input("Role", user.role_name or "Unknown", disabled=True)
    st.text_input("Last Login", user.last_login or "—", disabled=True)
