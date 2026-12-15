import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv
BASE_DIR=Path(__file__).resolve().parent.parent
# Explicit process environment (systemd, Docker, CI) takes precedence.
load_dotenv(BASE_DIR / '.env', override=False, interpolate=False)
SECRET_KEY=os.getenv('DJANGO_SECRET_KEY','').strip()
if not SECRET_KEY or SECRET_KEY=='CHANGE_ME':
    raise ImproperlyConfigured('Set DJANGO_SECRET_KEY in .env or the process environment.')
DEBUG=os.getenv('DJANGO_DEBUG')=='1'
ALLOWED_HOSTS=[s.strip() for s in os.getenv('DJANGO_ALLOWED_HOSTS','localhost,127.0.0.1').split(',') if s.strip()]
INSTALLED_APPS=['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','desk']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF='light.urls'
TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'db.sqlite3'}}
if os.getenv('PGDATABASE'):
    DATABASES['default']={'ENGINE':'django.db.backends.postgresql','NAME':os.environ['PGDATABASE'],'USER':os.environ['PGUSER'],'PASSWORD':os.environ['PGPASSWORD'],'HOST':os.getenv('PGHOST','localhost'),'PORT':os.getenv('PGPORT','5432')}
STATIC_URL='/static/'
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
USE_TZ=True
SESSION_COOKIE_SECURE=not DEBUG
CSRF_COOKIE_SECURE=not DEBUG
SECURE_SSL_REDIRECT=not DEBUG
LOGIN_URL='/admin/login/'
AUTH_PASSWORD_VALIDATORS=[{'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator','OPTIONS':{'min_length':12}},{'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'}]

STATIC_ROOT=BASE_DIR/'staticfiles'
WSGI_APPLICATION='light.wsgi.application'

LIGHT_EMAIL_ENABLED=os.getenv('LIGHT_EMAIL_ENABLED')=='1'
EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST=os.getenv('EMAIL_HOST','localhost')
EMAIL_PORT=int(os.getenv('EMAIL_PORT','587'))
EMAIL_HOST_USER=os.getenv('EMAIL_HOST_USER','')
EMAIL_HOST_PASSWORD=os.getenv('EMAIL_HOST_PASSWORD','')
EMAIL_USE_TLS=os.getenv('EMAIL_USE_TLS','1')=='1'
EMAIL_USE_SSL=os.getenv('EMAIL_USE_SSL','0')=='1'
EMAIL_TIMEOUT=15
DEFAULT_FROM_EMAIL=os.getenv('DEFAULT_FROM_EMAIL','light@localhost')
if os.getenv('LIGHT_CACHE_LOCATION'):
    CACHES={'default':{'BACKEND':'django.core.cache.backends.redis.RedisCache','LOCATION':os.environ['LIGHT_CACHE_LOCATION']}}

# Opt in only behind a trusted proxy that replaces this header.
if os.getenv('LIGHT_TRUST_HTTPS_PROXY')=='1':
    SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
SECURE_HSTS_SECONDS=int(os.getenv('LIGHT_HSTS_SECONDS','0'))
SECURE_CONTENT_TYPE_NOSNIFF=True
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SAMESITE='Lax'
CSRF_COOKIE_SAMESITE='Lax'
CSRF_TRUSTED_ORIGINS=[s.strip() for s in os.getenv('DJANGO_CSRF_TRUSTED_ORIGINS','').split(',') if s.strip()]
