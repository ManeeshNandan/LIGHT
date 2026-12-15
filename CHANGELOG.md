# Changelog

## 2.0.0 — Release build
- Freeze the qualified v1.9 feature set, update demo cache/version and consolidate release and deployment guidance.
- Record successful v1.9 database, recovery, dependency, browser and Pages workflows.
- No schema or ticket workflow changes. Exact-build qualification and environment acceptance remain required.

## 1.9.0 — Browser experience
- Extend local demo workflow and add real Django browser regression and screenshot capture.

## 1.8.0 — Integration and release qualification
- End-to-end Django regression covering specifications, team SLA, attendance, hold, dependencies, reopening, notifications and management analytics.
- Prevent teamless escalation recipients; validate malformed dependency kind; reduce email preference lookups.
- Benchmark both dashboard and management analytics with synthetic device specifications.
- Clarify static demo limitations.

## 1.7.0 — Management analytics
- Live pending workload by technician, department and team, scoped drill-down, resolution-overdue and dependency counts, recurring category and specification analytics.
- Apply notification email opt-out consistently at escalation queue creation.

## 1.6.0 — Notification centre
- Unread counter polling, inbox filtering, per-user channel preferences, opt-in foreground-session browser alerts and deduplicated SLA warnings.

## 1.5.0 — Complaint specifications
- Configurable category fields, seeded technical categories, dynamic form, validated historical snapshots.
- Update reopening regression test for mandatory reason policy.

## 1.4.0 — Internal IT tickets and reopening
- Internal ticket origins, own-team self-assignment, employee visibility protection, reopening history and notifications.

## 1.3.0 — Hold and dependencies
- Explicit on-hold status and public reason, dependency ownership and deadlines, follow-up history, completion gate and deduplicated overdue reminders.

## 1.2.0 — Team SLA matrix
- Team/priority policy, immutable new-ticket deadlines, explicit acknowledgement and attendance, staged deduplicated escalation.

## 1.1.0 — IT leadership
- Add IT Head and IT Supervisor roles, scoped permissions, operational dashboards and escalation recipients.
- Extend employee provisioning for supervisors and add fictional leadership demo accounts.

## 1.0.1 — Environment configuration
- Load project-root `.env` using python-dotenv without overriding process variables.
- Add a safe `.env.example`, ignore secret files, document local and production setup.
- Reject missing or placeholder Django secret keys.

## 1.0.0 — First release build
- Freeze the ticketing feature set for the initial 1.0 release.
- Record successful RC1 qualification and publish installation and release guidance.
- Update demo version and service worker cache; no new backend behavior.

## 1.0.0-rc.1 — Release candidate
- Add a human-readable administrator operational health page with aggregate email states and escalation counts.
- Record v0.27 qualification and maintain explicit production acceptance gates.
- No new ITSM modules; preserve ticketing workflow and demo.

## 0.27 — Final pre-release candidate
- Record verified recovery and database qualification results.
- Add authenticated admin-only operational health summary and permission tests.
- Publish links to verified CI screenshot artifacts and release acceptance criteria.

## 0.26 — Release candidate
- Fix SQLite-incompatible SLA duration multiplication while preserving PostgreSQL aggregation.
- Align PostgreSQL recovery client and server versions.
- Add regression coverage for SLA snapshots, zero-hour fallback and default policies.
- Record measured synthetic benchmark results and release acceptance gates.

## 0.25
- Dashboard aging aggregation, account-level login throttling, recovery CI.
- PostgreSQL benchmark passed; SQLite and recovery compatibility failures identified.

## 0.24
- Simultaneous PostgreSQL writer tests, synthetic benchmark, deployment examples and user guide.

## 0.20–0.23
- Browser lifecycle tests, production preflight, ticket revisions, email retry tests, related tickets and workflow restrictions.

## 0.15–0.19
- Department analytics, customizable widgets, satisfaction charts, quick actions, templates, bulk operations and escalation.

## Earlier builds
- Department-scoped employee portal, internal IT teams, manager and CIO dashboards, ticket transfers, SLA, attachments, notifications and animated branding.
