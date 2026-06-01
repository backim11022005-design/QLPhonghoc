"""Tests for maintenance backend."""

from app.services.maintenance_service import MaintenanceService

from tests.helpers import BackendTestCase


class MaintenanceServiceTest(BackendTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = MaintenanceService()

    def test_high_priority_ticket_sets_room_to_maintenance(self) -> None:
        room = self.classroom("A305")

        result = self.service.create_ticket(
            classroom_id=room.id,
            reported_by=self.teacher.id,
            title="Máy chiếu không khởi động",
            description="Máy chiếu trong phòng không lên nguồn khi bắt đầu tiết học.",
            priority="high",
        )

        self.assertTrue(result.success)
        self.assertEqual(self.classrooms.find_by_id(room.id).status, "maintenance")

    def test_resolve_high_priority_ticket_updates_status_and_room(self) -> None:
        room = self.classroom("A305")
        ticket = self.service.create_ticket(
            classroom_id=room.id,
            reported_by=self.teacher.id,
            title="Máy chiếu không khởi động",
            description="Máy chiếu trong phòng không lên nguồn khi bắt đầu tiết học.",
            priority="high",
        )
        self.assertTrue(ticket.success)

        assigned = self.service.assign_ticket(self.admin.id, ticket.data.id, self.staff.id)
        self.assertTrue(assigned.success)

        resolved = self.service.update_status(
            self.staff.id,
            ticket.data.id,
            "resolved",
            "Đã thay dây nguồn và kiểm tra lại máy chiếu.",
        )

        self.assertTrue(resolved.success)
        self.assertEqual(resolved.data.status, "resolved")
        self.assertIsNotNone(resolved.data.resolved_at)
        self.assertEqual(self.classrooms.find_by_id(room.id).status, "available")

