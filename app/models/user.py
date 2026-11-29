"""User and Role models."""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from .base import BaseModel
import json


@dataclass
class Role(BaseModel):
    name: str = ""
    description: str = ""
    permissions: List[str] = field(default_factory=list)

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions or "all" in self.permissions

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Role':
        perms = data.get('permissions', '[]')
        if isinstance(perms, str):
            try:
                perms = json.loads(perms)
            except Exception:
                perms = []
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            description=data.get('description', ''),
            permissions=perms,
            created_at=data.get('created_at')
        )

    def validate(self) -> bool:
        return bool(self.name and self.name.strip())


@dataclass
class User(BaseModel):
    username: str = ""
    email: str = ""
    password_hash: str = ""
    role_id: int = 0
    is_active: int = 1
    last_login: Optional[str] = None
    role_name: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        return cls(
            id=data.get('id'),
            username=data.get('username', ''),
            email=data.get('email', ''),
            password_hash=data.get('password_hash', ''),
            role_id=data.get('role_id', 0),
            is_active=data.get('is_active', 1),
            last_login=data.get('last_login'),
            created_at=data.get('created_at'),
            role_name=data.get('role_name')
        )

    def validate(self) -> bool:
        return bool(self.username and self.email and self.password_hash)
