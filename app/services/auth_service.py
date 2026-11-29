"""Authentication and authorization service."""
import hashlib
import secrets
import json
from typing import Optional, List
from datetime import datetime
from ..models.user import User, Role
from ..database.connection import execute_query, execute_write


class AuthService:
    """Handles user authentication, roles, and permissions."""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using SHA-256 with salt."""
        salt = "EIMS_SALT_2024"
        return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        return AuthService.hash_password(password) == password_hash

    # --- Role Management ---

    @staticmethod
    def create_role(name: str, description: str, permissions: List[str]) -> int:
        role = Role(name=name, description=description, permissions=permissions)
        if not role.validate():
            raise ValueError("Invalid role data")
        return execute_write(
            "INSERT INTO roles (name, description, permissions) VALUES (?,?,?)",
            (name, description, json.dumps(permissions))
        )

    @staticmethod
    def get_all_roles() -> List[Role]:
        rows = execute_query("SELECT * FROM roles ORDER BY name")
        return [Role.from_dict(r) for r in rows]

    @staticmethod
    def get_role_by_id(role_id: int) -> Optional[Role]:
        rows = execute_query("SELECT * FROM roles WHERE id=?", (role_id,))
        return Role.from_dict(rows[0]) if rows else None

    @staticmethod
    def update_role(role_id: int, name: str, description: str, permissions: List[str]):
        execute_write(
            "UPDATE roles SET name=?, description=?, permissions=? WHERE id=?",
            (name, description, json.dumps(permissions), role_id)
        )

    # --- User Management ---

    @staticmethod
    def create_user(username: str, email: str, password: str, role_id: int) -> int:
        if AuthService.get_user_by_username(username):
            raise ValueError(f"Username '{username}' already exists")
        password_hash = AuthService.hash_password(password)
        return execute_write(
            "INSERT INTO users (username, email, password_hash, role_id) VALUES (?,?,?,?)",
            (username, email, password_hash, role_id)
        )

    @staticmethod
    def authenticate(username: str, password: str) -> Optional[User]:
        rows = execute_query(
            """SELECT u.*, r.name as role_name FROM users u
               JOIN roles r ON u.role_id = r.id
               WHERE u.username=? AND u.is_active=1""",
            (username,)
        )
        if not rows:
            return None
        user = User.from_dict(rows[0])
        if AuthService.verify_password(password, user.password_hash):
            execute_write(
                "UPDATE users SET last_login=? WHERE id=?",
                (datetime.now().isoformat(), user.id)
            )
            return user
        return None

    @staticmethod
    def get_user_by_username(username: str) -> Optional[User]:
        rows = execute_query(
            "SELECT u.*, r.name as role_name FROM users u JOIN roles r ON u.role_id=r.id WHERE u.username=?",
            (username,)
        )
        return User.from_dict(rows[0]) if rows else None

    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[User]:
        rows = execute_query(
            "SELECT u.*, r.name as role_name FROM users u JOIN roles r ON u.role_id=r.id WHERE u.id=?",
            (user_id,)
        )
        return User.from_dict(rows[0]) if rows else None

    @staticmethod
    def get_all_users() -> List[User]:
        rows = execute_query(
            "SELECT u.*, r.name as role_name FROM users u JOIN roles r ON u.role_id=r.id ORDER BY u.username"
        )
        return [User.from_dict(r) for r in rows]

    @staticmethod
    def update_user(user_id: int, email: str, role_id: int, is_active: int):
        execute_write(
            "UPDATE users SET email=?, role_id=?, is_active=? WHERE id=?",
            (email, role_id, is_active, user_id)
        )

    @staticmethod
    def change_password(user_id: int, new_password: str):
        password_hash = AuthService.hash_password(new_password)
        execute_write("UPDATE users SET password_hash=? WHERE id=?", (password_hash, user_id))

    @staticmethod
    def user_has_permission(user: User, permission: str) -> bool:
        role = AuthService.get_role_by_id(user.role_id)
        if not role:
            return False
        return role.has_permission(permission)
