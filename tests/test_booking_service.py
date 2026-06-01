"""Tests for booking request backend."""

from app.services.booking_service import BookingService
from app.services.schedule_service import ScheduleService

from tests.helpers import BackendTestCase


class BookingServiceTest(BackendTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.booking_service = BookingService()
        self.schedule_service = ScheduleService()

    def test_create_booking_for_maintenance_room_fails(self) -> None:
        room = self.classroom("B304")

        result = self.booking_service.create_request(
            academic_term_id=self.active_term.id,
            classroom_id=room.id,
            requested_by=self.teacher.id,
            purpose="Mượn phòng học bù",
            booking_date="2026-05-29",
            start_time="08:00",
            end_time="09:00",
        )

        self.assertFalse(result.success)
        self.assertIn("classroom_id", result.errors)

    def test_approve_booking_creates_schedule(self) -> None:
        room = self.classroom("A305")
        request = self.booking_service.create_request(
            academic_term_id=self.active_term.id,
            classroom_id=room.id,
            requested_by=self.teacher.id,
            purpose="Mượn phòng seminar nhóm nghiên cứu",
            booking_date="2026-05-29",
            start_time="16:00",
            end_time="17:00",
        )
        self.assertTrue(request.success)

        approved = self.booking_service.approve_request(request.data.id, self.admin.id)

        self.assertTrue(approved.success)
        self.assertEqual(approved.data.status, "approved")

        schedules = self.schedule_service.get_schedule_by_classroom(
            room.id,
            "2026-05-29",
            "2026-05-29",
        )
        generated = [
            schedule
            for schedule in schedules.data
            if schedule.subject_name == "Mượn phòng"
            and schedule.start_time == "16:00"
            and schedule.end_time == "17:00"
        ]
        self.assertEqual(len(generated), 1)

    def test_approve_booking_fails_if_room_has_been_scheduled(self) -> None:
        room = self.classroom("A305")
        request = self.booking_service.create_request(
            academic_term_id=self.active_term.id,
            classroom_id=room.id,
            requested_by=self.teacher.id,
            purpose="Mượn phòng thảo luận chuyên đề",
            booking_date="2026-05-29",
            start_time="16:00",
            end_time="17:00",
        )
        self.assertTrue(request.success)

        schedule = self.schedule_service.create_schedule(
            academic_term_id=self.active_term.id,
            classroom_id=room.id,
            created_by=self.admin.id,
            subject_name="Lịch phát sinh sau yêu cầu",
            teacher_name="Trần Minh Quân",
            class_name="CNTT K20B",
            study_date="2026-05-29",
            start_time="16:30",
            end_time="17:30",
            purpose="Kiểm thử duyệt booking khi phòng đã bị đặt",
        )
        self.assertTrue(schedule.success)

        approved = self.booking_service.approve_request(request.data.id, self.admin.id)

        self.assertFalse(approved.success)
        self.assertIn("time_range", approved.errors)

