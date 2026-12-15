from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LearnerDeadline:
    email: str
    deadline: date
    completed: bool


@dataclass(frozen=True)
class CourseReportRequest:
    course_id: str
    course_title: str
    learners: list[LearnerDeadline]
    educator_email: str


@dataclass(frozen=True)
class LearnerStatus:
    email: str
    deadline: date
    status: str


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


def classify_learner(learner: LearnerDeadline, today: date) -> LearnerStatus:
    status = "on_time" if learner.completed else "due"
    return LearnerStatus(learner.email, learner.deadline, status)


def build_report(request: CourseReportRequest, today: date) -> tuple[str, list[LearnerStatus]]:
    statuses = [classify_learner(item, today) for item in request.learners]
    lines = [f"Course: {request.course_title} ({request.course_id})", ""]
    lines.extend(f"{item.email} | due {item.deadline.isoformat()} | {item.status}" for item in statuses)
    return "\n".join(lines), statuses


def write_pdf(text: str, target: Path) -> None:
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 11 Tf 54 760 Td ({escaped.replace(chr(10), ') Tj 0 -16 Td (')}) Tj ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream",
    ]
    pdf = "%PDF-1.4\n"
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(pdf.encode("latin-1")))
        pdf += f"{number} 0 obj\n{obj}\nendobj\n"
    xref = len(pdf.encode("latin-1"))
    pdf += "xref\n0 6\n0000000000 65535 f \n"
    pdf += "".join(f"{offset:010d} 00000 n \n" for offset in offsets[1:])
    pdf += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    target.write_bytes(pdf.encode("latin-1"))


class InfraiEmailClient:
    def __init__(self, key: str, opener: Any = urllib.request.urlopen):
        self.key = key
        self.opener = opener

    def send(self, to: str, subject: str, body: str) -> dict[str, Any]:
        payload = json.dumps({"to": to, "subject": subject, "body": body}).encode()
        request = urllib.request.Request(
            "https://api.infrai.cc/v1/email/send",
            data=payload,
            method="POST",
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    envelope = json.loads(response.read().decode())
                    if not envelope.get("ok"):
                        raise InfraiError(envelope.get("error"), response.status)
                    return envelope["data"]
            except urllib.error.HTTPError as error:
                if error.code != 429 or attempt == 2:
                    raise
                retry_after = error.headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else 2**attempt)
        raise RuntimeError("email request did not complete")


class ReportService:
    def __init__(self, email_client: InfraiEmailClient):
        self.email_client = email_client

    def deliver(self, request: CourseReportRequest, target: Path, today: date) -> dict[str, Any]:
        report, _ = build_report(request, today)
        write_pdf(report, target)
        return self.email_client.send(request.educator_email, f"Course report: {request.course_title}", report + f"\nPDF: {target.name}")


def main() -> None:
    recipient = os.environ["REPORT_TO"]
    request = CourseReportRequest(
        "python-101", "Python foundations", [LearnerDeadline("learner@example.com", date(2026, 11, 1), False)], recipient
    )
    result = ReportService(InfraiEmailClient(os.environ["INFRAI_API_KEY"])).deliver(request, Path("course-report.pdf"), date(2026, 10, 23))
    print(f"sent report: {result['message_id']}")


if __name__ == "__main__":
    main()
