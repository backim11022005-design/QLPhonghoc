"""Standard result object returned by service methods."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ServiceResult:
    success: bool
    message: str = ""
    data: Any = None
    errors: dict[str, str] = field(default_factory=dict)

    @classmethod
    def ok(cls, message: str = "", data: Any = None) -> "ServiceResult":
        return cls(success=True, message=message, data=data)

    @classmethod
    def fail(
        cls,
        message: str,
        errors: dict[str, str] | None = None,
        data: Any = None,
    ) -> "ServiceResult":
        return cls(
            success=False,
            message=message,
            data=data,
            errors=errors or {},
        )

