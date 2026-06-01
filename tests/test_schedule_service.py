"""Tests for schedule backend."""

from app.services.schedule_service import ScheduleService

from tests.helpers import BackendTestCase


class ScheduleServiceTest(BackendTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = ScheduleService()

    def test_create_schedule_overlapping_existing_schedule_fails(self) -> None:
        room = self.classroom("A101")

        result = self.service.create_schedule(
            academic_term_id=self.active_term.id,
            classroom_id=room.id,
            created_by=self.admin.id,
            subject_name="Kiểm thử trùng lịch",
            teacher_name="Nguyễn Văn Bình",
            class_name="CNTT K20A",
            study_date="2026-05-26",
            start_time="08:00",
            end_time="09:00",
            purpose="Kiểm thử backend",
        )

        self.assertFalse(result.success)
        self.assertIn("time_range", result.errors)

