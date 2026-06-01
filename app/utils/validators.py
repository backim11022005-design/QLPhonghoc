"""Common validation helpers for services and forms."""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any


EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_PATTERN = re.compile(r"^(0|\+84)([0-9]{8,10})$")
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMATS = ("%H:%M", "%H:%M:%S")


def is_required(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def is_email(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return bool(EMAIL_PATTERN.fullmatch(value.strip()))


def is_phone(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    normalized = value.strip().replace(" ", "").replace("-", "")
    return bool(PHONE_PATTERN.fullmatch(normalized))


def is_positive_int(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    try:
        return int(value) > 0 and str(value).strip() == str(int(value))
    except (TypeError, ValueError, AttributeError):
        return False


def is_valid_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.strptime(value.strip(), DATE_FORMAT)
        return True
    except ValueError:
        return False


def is_valid_time(value: Any) -> bool:
    return _parse_time(value) is not None


def is_time_range_valid(start_time: Any, end_time: Any) -> bool:
    parsed_start = _parse_time(start_time)
    parsed_end = _parse_time(end_time)
    if parsed_start is None or parsed_end is None:
        return False
    return parsed_start < parsed_end


def require_fields(values: dict[str, Any], field_names: list[str]) -> dict[str, str]:
    errors: dict[str, str] = {}
    for field_name in field_names:
        if not is_required(values.get(field_name)):
            errors[field_name] = "Trường này không được để trống."
    return errors


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    for time_format in TIME_FORMATS:
        try:
            return datetime.strptime(value, time_format)
        except ValueError:
            continue
    return None
