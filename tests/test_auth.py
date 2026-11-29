"""Tests for authentication service."""
import pytest
from app.services.auth_service import AuthService


class TestPasswordHashing:
    def test_hash_password_returns_string(self):
        result = AuthService.hash_password("mypassword")
        assert isinstance(result, str)
        assert len(result) == 64  # SHA-256 hex

    def test_verify_password_correct(self):
        hashed = AuthService.hash_password("secret123")
        assert AuthService.verify_password("secret123", hashed) is True

    def test_verify_password_incorrect(self):
        hashed = AuthService.hash_password("secret123")
        assert AuthService.verify_password("wrong", hashed) is False

    def test_different_passwords_different_hashes(self):
        h1 = AuthService.hash_password("pass1")
        h2 = AuthService.hash_password("pass2")
        assert h1 != h2


class TestRoleManagement:
    def test_create_role(self, test_db):
        role_id = AuthService.create_role("tester", "Test Role", ["read", "write"])
        assert role_id is not None
        assert role_id > 0

    def test_get_all_roles(self, test_db):
        AuthService.create_role("admin", "Admin", ["all"])
        AuthService.create_role("viewer", "Viewer", ["read"])
        roles = AuthService.get_all_roles()
        assert len(roles) >= 2

    def test_role_has_permission(self, test_db):
        rid = AuthService.create_role("power", "Power User", ["products.read", "orders.write"])
        role = AuthService.get_role_by_id(rid)
        assert role.has_permission("products.read") is True
        assert role.has_permission("orders.write") is True
        assert role.has_permission("admin.delete") is False

    def test_admin_role_has_all_permissions(self, test_db):
        rid = AuthService.create_role("superadmin", "Admin", ["all"])
        role = AuthService.get_role_by_id(rid)
        assert role.has_permission("any.permission") is True

    def test_duplicate_role_name_raises(self, test_db):
        AuthService.create_role("unique_role", "Role", ["read"])
        with pytest.raises(Exception):
            AuthService.create_role("unique_role", "Duplicate", ["write"])


class TestUserManagement:
    def test_create_user(self, test_db):
        rid = AuthService.create_role("basic", "Basic", ["read"])
        uid = AuthService.create_user("testuser", "test@test.com", "password123", rid)
        assert uid is not None
        assert uid > 0

    def test_authenticate_valid_credentials(self, test_db):
        rid = AuthService.create_role("basic", "Basic", ["read"])
        AuthService.create_user("authuser", "auth@test.com", "MyPass123", rid)
        user = AuthService.authenticate("authuser", "MyPass123")
        assert user is not None
        assert user.username == "authuser"

    def test_authenticate_invalid_password(self, test_db):
        rid = AuthService.create_role("basic", "Basic", ["read"])
        AuthService.create_user("authuser2", "auth2@test.com", "correct", rid)
        result = AuthService.authenticate("authuser2", "wrong")
        assert result is None

    def test_authenticate_nonexistent_user(self, test_db):
        result = AuthService.authenticate("doesnotexist", "anypassword")
        assert result is None

    def test_duplicate_username_raises(self, test_db):
        rid = AuthService.create_role("basic", "Basic", ["read"])
        AuthService.create_user("dupuser", "dup@test.com", "pass", rid)
        with pytest.raises(ValueError, match="already exists"):
            AuthService.create_user("dupuser", "dup2@test.com", "pass", rid)

    def test_get_user_by_username(self, test_db):
        rid = AuthService.create_role("basic", "Basic", ["read"])
        AuthService.create_user("findme", "findme@test.com", "pass", rid)
        user = AuthService.get_user_by_username("findme")
        assert user is not None
        assert user.email == "findme@test.com"

    def test_get_all_users(self, test_db):
        rid = AuthService.create_role("basic", "Basic", ["read"])
        AuthService.create_user("u1", "u1@test.com", "pass", rid)
        AuthService.create_user("u2", "u2@test.com", "pass", rid)
        users = AuthService.get_all_users()
        assert len(users) >= 2

    def test_user_permission_check(self, seeded_db):
        admin = AuthService.get_user_by_username("testadmin")
        assert AuthService.user_has_permission(admin, "any.thing") is True

        mgr = AuthService.get_user_by_username("testmanager")
        assert AuthService.user_has_permission(mgr, "products.read") is True
        assert AuthService.user_has_permission(mgr, "admin.delete") is False
