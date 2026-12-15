# LIGHT deployment (Ubuntu)
Use a dedicated unprivileged service account and PostgreSQL. The Pages site is a fictional demo, not a production server.
```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt gunicorn
cp .env.example .env
chmod 600 .env
python -c 'import secrets; print(secrets.token_urlsafe(64))'
# Edit .env and replace CHANGE_ME with the generated key.
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```
For production persist a unique secret in a restricted environment file, configure PGDATABASE, PGUSER, PGPASSWORD, PGHOST, PGPORT and DJANGO_ALLOWED_HOSTS, set DJANGO_DEBUG=0, collectstatic, and run gunicorn light.wsgi:application behind a trusted HTTPS reverse proxy. Configure SECURE_PROXY_SSL_HEADER only if the proxy strips and sets that header reliably. Create Department and Profile records for the administrator, plus IT teams and categories. Set passwords via Django administration before activating provisioned employees. Back up PostgreSQL including attachments. This is a pre-release; the committed baseline migration is intended for fresh databases. Existing pre-release databases require a schema comparison and a reviewed migration plan; do not blindly fake migrations. Do not use live patient data until security and deployment validation are complete.

## Scheduled ticket jobs
Run `python manage.py process_ticket_jobs` every minute using a single systemd timer or cron worker. Set LIGHT_EMAIL_ENABLED=1 and configure EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, DEFAULT_FROM_EMAIL and one TLS mode to enable mail. Emails contain no ticket details. Configure LIGHT_CACHE_LOCATION with a shared Redis URL and install redis for multi-worker login throttling. The throttle counts attempts per source IP and applies to the employee login, not Django admin. Behind a proxy configure trusted client IP handling or the limit will be shared. SMTP acceptance is not delivery confirmation; a crash after SMTP acceptance can cause duplicate delivery.

## Backup and restore
For PostgreSQL, create encrypted, access-controlled backups using `pg_dump -Fc -d "$PGDATABASE" -f light.dump` (configure connection details securely). Restore only into a separate empty test database with `pg_restore --exit-on-error -d light_restore light.dump`. Verify employee counts, ticket counts, attachment downloads and login before approving recovery. Backups contain sensitive ticket data; restrict access and retention. Never restore over a live database without a reviewed recovery plan.

## Production preflight
Install gunicorn and redis in the deployment environment, configure the environment variables, then run `python manage.py check_production` and `python manage.py check --deploy`. Only set LIGHT_TRUST_HTTPS_PROXY=1 when your trusted reverse proxy strips incoming X-Forwarded-Proto and sets its own value. Enable HSTS via LIGHT_HSTS_SECONDS after HTTPS verification. Run browser smoke tests and inspect CI screenshot artifacts; perform VAPT and real-device testing before rollout.

## Concurrent updates
The Django ticket detail form submits a revision token. A stale edit is rejected with HTTP 409; reload the ticket before applying changes. Legacy API clients may omit the token, but should send the revision returned by the ticket API. Bulk changes increment the same revision. Email tests mock SMTP acceptance and failures; validate the real corporate SMTP server separately.

## Qualification benchmark
On a disposable development database only, run `python manage.py benchmark_light --rows 10000 --runs 5 --confirm-disposable-db`. Synthetic records are rolled back. The command reports insertion time, dashboard request times and query counts. It does not simulate simultaneous users or prove production capacity. Example service units are in `deploy/`.

## Authentication and recovery qualification
Employee login limits attempts per IP and normalized employee ID for five minutes. Both count successful attempts as well as failures. Configure a trusted reverse proxy and shared Redis; account-based throttling can temporarily affect legitimate users. Django admin requires separate protection. The recovery CI exercises PostgreSQL dump and restore with synthetic attachment bytes; repeat against a protected staging backup before deployment.

Use pg_dump and pg_restore from the same PostgreSQL major version as the database server for recovery rehearsals. v0.25 CI exposed a newer-client transaction_timeout incompatibility; v0.26 explicitly uses PostgreSQL 16 tools against the PostgreSQL 16 service.

## Upgrading a previously migrated LIGHT database
Back up PostgreSQL and test the backup restoration before changing the deployed code. Review the migration plan with `python manage.py migrate --plan`, then apply committed migrations in a maintenance window, collect static assets, restart the web service and run smoke tests. Do not blindly fake the initial migration for databases created before version-controlled migrations were introduced. Retain the previous application revision and a verified backup; reverting application code alone is not a database rollback. The 1.0 build introduces no new database migration over RC1.

## Environment file
For a single local or server installation, copy `.env.example` to the project-root `.env`, restrict permissions to the service account (0600), and edit the values. Use `DJANGO_DEBUG=0`, explicit allowed hosts, PostgreSQL and Redis in production. Alternatively retain the existing systemd `/etc/light/light.env` configuration; systemd exports variables which take precedence over project `.env`. Avoid conflicting copies of the same values. Do not put `.env` in a public web root or Git. PostgreSQL CLI commands do not automatically read the Django dotenv file; supply their connection parameters separately through a secure mechanism.

## v2.0 upgrade and acceptance
1. Back up the database and current code revision; test restoration separately. Preserve your existing .env or authoritative systemd environment file.
2. Upgrade in staging: install requirements plus gunicorn and redis, inspect `python manage.py migrate --plan`, apply `python manage.py migrate`, collect static files, and run production preflight checks. v2.0 adds no migration, but earlier versions may have pending migrations through 0011_notification_preferences.
3. Configure actual IT teams, category fields, supervisors, IT Head and team/priority SLA policies in Django admin. Default SLA examples are not organizational commitments.
4. Verify one complete hardware ticket lifecycle, including role restrictions, attendance, hold, vendor dependency, resolution and reopening. Verify internal tickets are invisible to employee accounts.
5. Enable the existing minute-scheduled jobs service and verify escalation and real SMTP delivery in staging. In-app notifications remain enabled even without SMTP.
6. Restart services after reviewing deployment changes. Validate HTTPS, Redis, physical mobile access, backup recovery, representative load and VAPT before production rollout. Roll back code and restore a verified compatible database backup if schema incompatibility requires it.
