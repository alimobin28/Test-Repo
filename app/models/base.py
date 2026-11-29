"""Base model class with common functionality."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class BaseModel(ABC):
    """Abstract base model with common fields."""
    id: Optional[int] = field(default=None)
    created_at: Optional[str] = field(default=None)

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        result = {}
        for key, value in self.__dict__.items():
            if not key.startswith('_'):
                result[key] = value
        return result

    @classmethod
    @abstractmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BaseModel':
        """Create model from dictionary."""
        pass

    def validate(self) -> bool:
        """Validate model data. Override in subclasses."""
        return True


@dataclass
class AuditMixin:
    """Mixin for audit fields."""
    is_active: int = field(default=1)
    created_at: Optional[str] = field(default=None)
