# ⚡ LIGHT v2.0

**Powering better support.** A mobile-friendly, white-label IT ticketing application built with Django.

[Interactive demo](https://maneeshnandan.github.io/LIGHT/) · [Deployment guide](DEPLOYMENT.md) · [Build results](https://github.com/ManeeshNandan/LIGHT/actions)

![Django checks](https://github.com/ManeeshNandan/LIGHT/actions/workflows/check.yml/badge.svg)
![Dependency audit](https://github.com/ManeeshNandan/LIGHT/actions/workflows/security.yml/badge.svg)

## What LIGHT does

LIGHT connects requesting departments to internal IT teams such as Infrastructure, HIS, Digital and SAP. Employees raise requests, technicians investigate, managers allocate work and the CIO reviews performance.

| Role | Workspace |
| --- | --- |
| Employee | Department tickets, replies, attachments, feedback |
| IT technician | Team queue, public replies, private notes, status and transfers |
| IT manager | Team performance, assignment, bulk actions and escalation |
| IT supervisor | Own-team assignment, daily workload and escalation |
| IT Head | Cross-team operational ticket management and analytics |
| CIO | Read-only organization-wide analytics |
| IT administrator | Directory, branding, policies and templates |

## Highlights

- Animated identity and responsive interfaces.
- Customizable charts, ticket aging, SLA, satisfaction and monthly throughput.
- Ticket history, closure reasons, common-issue and response templates.
- Scoped duplicate suggestions and atomic bulk operations.
- Team-specific acknowledgement, attendance and resolution SLA policies with advance reminders and staged escalation.
- Internal IT tickets, hold reasons, vendor dependencies, follow-ups and reopening history.
- Dynamic hardware, software, network, SAP and HIS specifications with mandatory field validation.
- Pending-ticket drill-downs by team, requesting department and technician; recurring model, asset and application analytics.
- Personal notification preferences, unread counts and persistent email outbox.
- PostgreSQL and SQLite CI, committed migrations and dependency auditing.

## Try the demo

The GitHub Pages preview is a separate, fictional browser application using local storage. Use 1001 for an employee, 9001 for an Infrastructure technician, 9101 for an Infrastructure manager, 9201 for an Infrastructure supervisor, 9800 for IT Head, 9900 for CIO or 9002 for admin. Never enter real employee or patient information. Bulk operations and server administration require Django.

## Local installation

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
chmod 600 .env
python -c 'import secrets; print(secrets.token_urlsafe(64))'
# Edit .env and replace CHANGE_ME with the generated key.
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Use Django admin to create departments, IT teams and user profiles, then sign in at /login/. See [DEPLOYMENT.md](DEPLOYMENT.md) for production prerequisites. Run `python manage.py test` for backend tests.

## Release status

Version 1.0.0 is the first feature-frozen software release build. Its preceding RC1 passed all five CI workflows. Verify CI for the exact release commit and complete environment-specific acceptance before production use. This is not a production security certification. Browser CI produces desktop and mobile screenshot artifacts and exercises creation, private notes, resolution, rating and reopening in the fictional demo. [View browser runs and screenshots](https://github.com/ManeeshNandan/LIGHT/actions/workflows/browser.yml). Production VAPT, SMTP integration, recovery rehearsal and organizational authentication integration remain necessary before use with sensitive data.

Administrators can add blocked status transitions in Django admin. By default existing transitions remain allowed. Related ticket links are visible only when both tickets are within the viewer's scope; creation requires IT staff access to both tickets.

## Qualification
PostgreSQL CI includes a two-writer conflict test and a synthetic 10,000-ticket dashboard benchmark. Results are available in the Django checks workflow artifacts. The benchmark is not a production load or capacity guarantee. See [User guide](USER_GUIDE.md) and [deployment examples](deploy/README.md).

[Release checklist](RELEASE_CHECKLIST.md) · [Recovery rehearsal](https://github.com/ManeeshNandan/LIGHT/actions/workflows/recovery.yml). The PostgreSQL backup/restore workflow uses synthetic fixtures only.

### Measured benchmark (v0.25)
The [PostgreSQL CI run](https://github.com/ManeeshNandan/LIGHT/actions/runs/49337366333) recorded 10,000 synthetic inserts in 0.82 seconds and three dashboard requests in 0.1569, 0.1439 and 0.1281 seconds (28 SQL queries per request). These are single-runner synthetic measurements, not a production capacity guarantee. v0.26 addresses SQLite duration arithmetic and mismatched PostgreSQL restore client versions.

### Verified v0.26 qualification
All five workflows passed on commit `da49a5b99ff056da6698f57e5ae935891619bae3`: database tests, dependency audit, browser lifecycle, PostgreSQL recovery and Pages deployment. PostgreSQL ran 25 tests. The 10,000-ticket benchmark measured 0.651 s insertion and 125.8, 101.2, 99.3 ms dashboard requests (28 queries each). These are independent synthetic CI runs, not a controlled speed comparison. [CI results](https://github.com/ManeeshNandan/LIGHT/actions/runs/49338766183) · [Desktop/mobile screenshot artifact](https://github.com/ManeeshNandan/LIGHT/actions/runs/49338766248/artifacts/16779924954).

### v0.27 qualification
All five workflows passed for `69fdf722398c93e46fd03e3f1c92b638660aa70b`. PostgreSQL: 26 tests passed; SQLite: 25 passed, one PostgreSQL-only concurrency test skipped. PostgreSQL recovery, browser lifecycle, dependency audit and deployment succeeded. The 10,000-ticket synthetic benchmark recorded insertion in 0.601 s and dashboard requests in 120.7, 99.0 and 102.0 ms (28 queries each). [Database CI](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339110215) · [Browser artifacts](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339110362) · [Recovery](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339110206).

### 1.0 release build
The exact RC1 commit `bbd3489e0ba1c204870ed85bf79886db66aa67ba` passed all five workflows: [database CI](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339517313), [browser lifecycle](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339517222), [dependency audit](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339517335), [PostgreSQL recovery](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339517259) and [Pages deployment](https://github.com/ManeeshNandan/LIGHT/actions/runs/49339517288). See [release notes](RELEASE_NOTES.md). The 1.0 build changes only version metadata and documentation; a release tag should point to the verified 1.0 commit, not an untested branch head.

## Environment configuration
All Django settings are loaded from the project-root `.env`, independent of the working directory. Copy `.env.example`, supply your own secret and database/mail values, and keep `.env` private. Existing process environment variables override file values. SQLite is the local default when `PGDATABASE` is empty. The public Pages demo does not read `.env` or use server credentials.

## v1.1 — IT leadership hierarchy
The IT Head has cross-team operational ticket access, assignment, escalation and reports, but cannot administer accounts or system settings. IT Supervisors can manage tickets and assignments within their own team. CIO remains read-only; System Admin retains configuration authority. Head accounts must be provisioned through Django administration; supervisor provisioning requires an active team. Demo IDs: 9800 (IT Head), 9201 (Infrastructure Supervisor), 9202 (HIS), 9203 (Digital), 9204 (SAP). This is role-based organizational scope, not a separate reporting-line tree.

## v1.2 — Team SLA matrix
Configure Team SLA policies in Django admin by team and priority. Each new ticket snapshots acknowledgement and attendance minutes, resolution hours, and escalation delays for manager, head and CIO. Supervisor escalation starts at breach; later stages run via the existing minute-scheduled ticket job. Explicit acknowledge and start-attendance actions record timestamps. Transfers retain original deadlines; older tickets keep resolution-only behavior. All deadlines are calendar time. In-app notifications are always generated for configured recipients; SMTP remains optional. The static demo does not simulate the new SLA engine.

## v1.3 — Hold and dependencies
Set On hold with a mandatory public reason. Holds do not pause SLA. IT staff can add vendor, internal team, parts, approval, user availability or other dependencies, specify responsible party and future completion deadline, record follow-ups and complete with notes. Pending dependencies block normal resolution/closure. Staff see dependency details; employees see only pending count and public hold reason. The minute-scheduled job sends one overdue reminder per dependency to current team staff and leadership. The responsible party is a text label, not an external notification address. Static demo retains its existing workflow.

## v1.4 — Internal IT tickets and reopening
IT staff can select self-reported, proactive monitoring or preventive ticket origin and optionally self-assign within their own team. Internal tickets are excluded from employee department scope and employee notifications. IT Head and admin can create internal tickets across teams without self-assignment. All completed-to-active transitions require a public reason, retain previous resolution in immutable reopening history and increment the reopening count. Reopening alerts current team and IT Head. Original SLA deadlines and escalation history are retained; no new SLA cycle is created. Existing tickets remain classified as employee requests. Static Pages demo only updates the version label.

## v1.5 — Dynamic complaint specifications
Category fields are configurable in Django admin under Category fields (text, non-negative integer, choice; mandatory/optional, ordering and active status). Migration seeds Hardware, Printer, Software, Network, SAP and HIS categories and starter fields without replacing existing categories. New tickets validate field keys, types, required values and choices server-side. Values and original labels are snapshotted on tickets; later schema edits do not rewrite historical details. Category selection and common-issue templates regenerate the form. Uncategorized tickets remain supported, and existing tickets need no backfill. Do not put credentials or patient information in specification fields. Static demo only updates its version.

## v1.6 — Notification centre
In-app notifications remain enabled regardless of email/browser preferences. The authenticated Django sidebar polls unread counts every 30 seconds. The inbox supports unread filtering, mark-all-read and personal email/browser settings. Browser alerts require permission, HTTPS or localhost, and an open LIGHT page; they are generic and shown for newly observed unread events while the page is hidden (not background push). Email is optional via SMTP and user preference; pending emails are cancelled if the recipient opts out before processing. Advance SLA warnings are deduplicated and target the assigned technician and supervisors, or team agents if unassigned, during the final third of the target up to 15 minutes. The scheduled job must run each minute. Static demo only changes version.

## v1.7 — Management analytics
The Django sidebar includes Pending & complaint analytics for supervisors, managers, IT Head, CIO and admin. Live backlog summaries include on-hold, unassigned, critical, escalated, resolution-overdue and dependency-blocked ticket counts; clickable team, department and assignee breakdowns lead to paginated scoped tickets. Historical employee-request cohorts (30/90/365 days) rank categories, repeated normalized subjects, model numbers, asset IDs and application values. Exact normalized matches are not semantic complaint clustering or evidence of confirmed hardware failures. Internal tickets contribute to live workload but not complaint rankings. All queries respect existing role scope. The Pages demo only updates its version. No migration required.

## v1.8 — Integration and qualification
All five v1.7 workflows passed: [database CI](https://github.com/ManeeshNandan/LIGHT/actions/runs/49502600392), [dependency audit](https://github.com/ManeeshNandan/LIGHT/actions/runs/49502600327), [recovery](https://github.com/ManeeshNandan/LIGHT/actions/runs/49502600293), [browser](https://github.com/ManeeshNandan/LIGHT/actions/runs/49502600272), [Pages](https://github.com/ManeeshNandan/LIGHT/actions/runs/49502600319). v1.8 adds a cross-feature request-to-reopening regression, guards teamless escalation recipients and malformed dependency types, reduces recipient preference queries and extends the synthetic benchmark to the management analytics page. No schema migration. The static demo explicitly labels backend-only functionality. See RELEASE_CHECKLIST.md for open production gates.

## v1.9 — Browser experience
The local demo now simulates internal ticket origins, dynamic specifications, acknowledgement/attendance, hold reasons, dependency completion and reopening counts. These are browser-local simulations, not server-side permissions or a live SLA engine. New CI browser coverage exercises actual Django login, hardware ticket creation, attendance, hold and management analytics and captures screenshots. v1.8 passed all five workflows, with 40 PostgreSQL tests and 10,000-row benchmark averages of 104.4 ms (dashboard, 29 queries) and 125.5 ms (analytics, 19 queries). All five v1.9 workflows subsequently passed, including real Django and static-demo browser tests.

## v2.0 — Release build
This build freezes the qualified v1.9 feature set and updates deployment and release documentation. No new database migration is introduced. [Release notes](RELEASE_NOTES.md) · [Acceptance checklist](RELEASE_CHECKLIST.md) · [v1.9 verified screenshot artifact](https://github.com/ManeeshNandan/LIGHT/actions/runs/49503249279/artifacts/16859933693) (GitHub retention applies; screenshot contents not visually reviewed). Exact v2.0 CI and production acceptance are separate gates; this is not a production certification.
