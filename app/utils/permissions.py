"""Backend permission helpers."""

from __future__ import annotations

from typing import Protocol


ADMIN = "admin"
STAFF = "staff"
TEACHER = "teacher"
STUDENT = "student"


class RoleUser(Protocol):
    role_code: str
    status: str


def is_active(user: RoleUser | None) -> bool:
    return user is not None and user.status == "active"


def is_admin(user: RoleUser | None) -> bool:
    return is_active(user) and user.role_code == ADMIN


def is_staff(user: RoleUser | None) -> bool:
    return is_active(user) and user.role_code == STAFF


def is_teacher(user: RoleUser | None) -> bool:
    return is_active(user) and user.role_code == TEACHER


def is_student(user: RoleUser | None) -> bool:
    return is_active(user) and user.role_code == STUDENT


def can_manage_users(user: RoleUser | None) -> bool:
    return is_admin(user)


def can_manage_classrooms(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_manage_devices(user: RoleUser | None) -> bool:
    return can_manage_classrooms(user)


def can_manage_schedules(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_approve_booking(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_manage_maintenance(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_view_statistics(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_view_activity_logs(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_view_all_bookings(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_view_all_maintenance(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user)


def can_create_booking(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user) or is_teacher(user) or is_student(user)


def can_report_maintenance(user: RoleUser | None) -> bool:
    return is_admin(user) or is_staff(user) or is_teacher(user) or is_student(user)

