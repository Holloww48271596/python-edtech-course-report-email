from datetime import date

from src.report_service import CourseReportRequest, LearnerDeadline, build_report


def test_report_marks_completed_and_incomplete_learners_by_deadline():
    request = CourseReportRequest(
        "course-7",
        "API basics",
        [
            LearnerDeadline("ready@example.com", date(2026, 10, 20), True),
            LearnerDeadline("pending@example.com", date(2026, 10, 20), False),
        ],
        "teacher@example.com",
    )

    report, statuses = build_report(request, date(2026, 10, 23))

    assert [item.status for item in statuses] == ["on_time", "due"]
    assert "pending@example.com | due 2026-10-20 | due" in report
