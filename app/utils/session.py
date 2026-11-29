"""Session state management for Streamlit."""
import streamlit as st
from typing import Optional
from ..models.user import User


def get_current_user() -> Optional[User]:
    return st.session_state.get('user')


def set_current_user(user: User):
    st.session_state['user'] = user


def clear_session():
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def is_authenticated() -> bool:
    return get_current_user() is not None


def require_auth():
    if not is_authenticated():
        st.error("Please log in to access this page.")
        st.stop()


def has_permission(permission: str) -> bool:
    user = get_current_user()
    if not user:
        return False
    from ..services.auth_service import AuthService
    return AuthService.user_has_permission(user, permission)


def require_permission(permission: str):
    require_auth()
    if not has_permission(permission):
        st.error(f"You don't have permission to access this feature.")
        st.stop()
