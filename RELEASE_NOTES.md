# LIGHT v1.0.0 — Powering better support

First feature-frozen release build of LIGHT, a Django-based IT ticketing system for organizations with multiple internal IT teams.

## Included
- Employee ID and password sign-in; departmental ticket visibility.
- IT team queues, assignments, transfers, public replies and private notes.
- Manager workload and performance insights; read-only CIO overview.
- SLA deadlines, escalation, resolution reasons, reopening and satisfaction ratings.
- Customizable dashboard widgets, animated branding and mobile-friendly interfaces.
- Ticket templates, reply presets, duplicate suggestions, related tickets and bulk actions.
- Revision conflict detection, access-scoped reports, notification outbox and administrator operational health.

## Qualification
All five workflows passed on RC1 commit bbd3489e0ba1c204870ed85bf79886db66aa67ba. Exact 1.0 build CI is a separate gate. Tests use synthetic fixtures and Chromium desktop/mobile viewport simulation; this is not a production capacity guarantee or VAPT certification.

## Installation
See README.md, DEPLOYMENT.md and USER_GUIDE.md. For upgrading, take a verified backup and review the migration plan before deployment. The public Pages preview is fictional and local to the browser, not a hosted Django backend.

## Remaining production acceptance
Validate corporate authentication, live SMTP, HTTPS and Redis configuration, physical mobile devices, representative multi-user load, backup recovery and VAPT in the deployment environment. Never enter real patient or employee information into the demo.

## Release publication
After exact-commit CI succeeds, create tag v1.0.0 at that commit and use these notes for the GitHub release.
