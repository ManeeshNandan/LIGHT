# LIGHT v2.0.0 — Powering better support

Feature-frozen release build of the Django IT ticketing application. This release builds on the qualified v1.9 commit and does not add database schema changes.

## Features
- Employee ID/password authentication and department-scoped employee requests; private IT-generated tickets.
- Internal IT teams, technicians, supervisors, managers, IT Head, read-only CIO and separate system administration.
- Assignments, transfers, ticket history, templates, attachments, related tickets, bulk operations, resolution and reopening reasons.
- Team/priority SLA policies, acknowledgement, attendance, resolution deadlines, advance reminders and staged escalation.
- Hold status, vendor and internal dependencies, follow-up records, overdue reminders and resolution gate.
- Configurable complaint specifications, including hardware model and asset identifiers.
- Notification centre, personal channel preferences, optional SMTP and administrator operational health.
- Responsive dashboards, animated branding, pending workload drill-downs and recurring complaint analytics.

## Qualification
All five workflows passed on v1.9 commit 3e7a16aa837b536c45dee05997deb745a6c93df4:
- [Django database CI](https://github.com/ManeeshNandan/LIGHT/actions/runs/49503249311)
- [Browser tests](https://github.com/ManeeshNandan/LIGHT/actions/runs/49503249279)
- [Dependency audit](https://github.com/ManeeshNandan/LIGHT/actions/runs/49503249245)
- [PostgreSQL recovery](https://github.com/ManeeshNandan/LIGHT/actions/runs/49503249317)
- [Pages deployment](https://github.com/ManeeshNandan/LIGHT/actions/runs/49503249271)

The v1.8 benchmark measured 104.4 ms average dashboard response (29 queries) and 125.5 ms average analytics response (19 queries), using 10,000 synthetic tickets. These are not production capacity measurements. Exact v2.0 CI remains a separate gate.

## Installation and upgrade
See README.md, DEPLOYMENT.md and USER_GUIDE.md. Preserve .env, back up PostgreSQL, apply pending migrations and validate in staging. Configure team SLA policies and the minute-scheduled job. The latest schema migration is 0011_notification_preferences; v2.0 itself adds none.

## Known boundaries
The public Pages site is a fictional local simulation, not a hosted Django service. SLA clocks use calendar time, holds do not pause them, transfers and reopened tickets retain original deadlines. Browser alerts require an open supported browser session. Vendor ownership is a text label, and complaint matching is normalized exact matching. SMTP delivery, corporate authentication integration, real-device testing, representative concurrent load and VAPT require environment acceptance.

## Release publication
After exact-commit CI succeeds and release acceptance is approved, create v2.0.0 tag at the verified commit and publish these release notes. No tag or GitHub release is created by this build.
