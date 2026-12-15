# LIGHT user guide

## Employee
Sign in using the assigned employee ID and password. Raise a ticket with subject, description, IT team and priority. Choose a common complaint template if available. Review possible existing tickets, then submit if needed. See department tickets, public replies, attachments and status. After resolution, rate the experience or reopen with a reason.

## Technician
Review the assigned IT team's queue. Open a ticket, reply publicly or choose an internal note. Transfer to another IT team if necessary. Record the resolution reason when resolving or closing. Related tickets may be linked by full reference if both are within your scope.

## Manager
Review team performance, workload, aging and SLA. Assign eligible technicians. Select up to 25 active tickets for a bulk operation, and provide a reason when escalating. A stale ticket edit returns a conflict; reload before retrying.

## CIO
Read-only organization-wide dashboard, team comparisons, ticket details, notifications and CSV reports. Customize widgets and use presentation mode. Preferences are saved in the browser.

## Administrator
Use Django admin to configure departments, profiles, IT teams, categories, SLA targets, ticket and reply templates, and blocked status transitions. Set employee passwords before activation. Keep system administration separate from the CIO role. Review audit records and the email outbox. Refer to DEPLOYMENT.md for preflight and backup procedures.

## IT Supervisor and IT Head
Supervisors manage daily queues, assignments, bulk actions and escalations within their team. The IT Head has operational authority across teams, including ticket updates and reports, without access to system administration. CIO remains read-only. System administrators create Head accounts in Django administration and assign supervisors to active IT teams.

## v2.0 operational workflow
Employees choose a complaint category, fill its required technical fields and submit to the responsible IT team. Supervisors assign work; technicians explicitly acknowledge and start attendance. Hold requires a public reason, and pending dependencies must be completed before resolution. Reopening requires a public reason and preserves history. IT staff can create private own-team tickets and use self-assignment; IT Head and admin can create internal tickets across teams. Leadership users can open Pending & complaint analytics from the sidebar. Email and browser preferences are in Notifications. The Pages demo is fictional and does not execute the server scheduler.
