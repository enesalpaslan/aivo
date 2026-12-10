"""Mock adaptörler (v1.0, K-02). Her uygulama `MOCK_BUILDERS`'a kendi türüyle eklenir."""

from typing import TYPE_CHECKING

from app.adapters.base import AdapterKind

if TYPE_CHECKING:
    from app.adapters.factory import Builder

MOCK_BUILDERS: dict[AdapterKind, "Builder"] = {}
