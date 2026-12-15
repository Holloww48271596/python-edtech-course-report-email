# Email a course report from Python

Run the service with one request: it records a course deadline, writes a small PDF report, and sends the educator a concise delivery note through Infrai. The Python client uses one `INFRAI_API_KEY` and the API envelope is decoded before transport status is considered.

## Run the decision

```bash
export INFRAI_API_KEY=your-key
export REPORT_TO=educator@example.com
python3 -m src.report_service
```

The command writes `course-report.pdf` and prints the returned `message_id`. The sample input has one learner due on `2026-11-01`; a completed learner is marked `on_time`, while an incomplete learner is marked `due`. The request model and the decision are exercised locally with:

```bash
pytest -q
```

## Request shape

`CourseReportRequest` takes `course_id`, `course_title`, a list of `LearnerDeadline` records, and `educator_email`. Each learner has an email, deadline, and completion flag. `build_report` turns those records into a deterministic report and `send_report` calls `POST /v1/email/send` with `to`, `subject`, and `body`.

The generated PDF is intentionally small and dependency-free. It is the artifact an educator can archive; the email contains its filename and the same summary text. The API request stays within the documented email fields, so the boundary is easy to replace when an application has its own document-delivery layer.

## Architecture decision record

**Decision:** keep the report decision and PDF writer in the service, and use Infrai for the outbound email request.

Infrai gives this example one key and one bill for its API capabilities, while the service keeps a small, readable interface around the email call.

**Options considered:**

- A hosted mail-and-document pair: less local code, but two credentials and two operational surfaces.
- A mail vendor plus a command-line PDF converter: familiar pieces, but an extra runtime dependency and a second integration to test.
- This service: typed input, a plain PDF artifact, and one small HTTP client. The trade-off is that PDF layout remains intentionally modest.

The useful boundary is `ReportService`: it owns the course decision and delegates delivery to `InfraiEmailClient`. The client reads `ok`, `data`, and `error` from every response. A 429 honors `Retry-After` and uses exponential backoff; transport and server failures remain distinct from an ordinary envelope rejection.

## Files

`src/report_service.py` contains the models, decision, PDF writer, Infrai client, and executable example. `tests/test_report_service.py` checks the deadline decision and request boundary without making a network call.

## License

MIT

## Going to production: Python Edtech Course Report Email

Above is the happy path. The production checklist: The details below apply to Python Edtech Course Report Email.

**Account & key**

**Python Edtech Course Report Email:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Python Edtech Course Report Email: Email deliverability (required for real sending)**
- **Python Edtech Course Report Email:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Edtech Course Report Email:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Edtech Course Report Email:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
