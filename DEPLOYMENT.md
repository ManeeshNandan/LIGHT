# LIGHT deployment (Ubuntu)
Use a dedicated unprivileged service account and PostgreSQL. The Pages site is a fictional demo, not a production server.
```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt gunicorn
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
export DJANGO_DEBUG=1
python manage.py makemigrations desk
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```
For production persist a unique secret in a restricted environment file, configure PGDATABASE, PGUSER, PGPASSWORD, PGHOST, PGPORT and DJANGO_ALLOWED_HOSTS, set DJANGO_DEBUG=0, collectstatic, and run gunicorn light.wsgi:application behind a trusted HTTPS reverse proxy. Configure SECURE_PROXY_SSL_HEADER only if the proxy strips and sets that header reliably. Create Department and Profile records for the administrator, plus IT teams and categories. Set passwords via Django administration before activating provisioned employees. Back up PostgreSQL including attachments. This is a pre-release; migrations must be generated for a fresh installation and reviewed before upgrading an existing database. Do not use live patient data until security and deployment validation are complete.
