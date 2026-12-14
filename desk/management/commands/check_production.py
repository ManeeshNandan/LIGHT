from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
class Command(BaseCommand):
    help='Check mandatory production settings without printing credentials.'
    def handle(self,*args,**kwargs):
        errors=[]
        if settings.DEBUG:errors.append('Disable DEBUG')
        if len(settings.SECRET_KEY)<50 or len(set(settings.SECRET_KEY))<8 or settings.SECRET_KEY.startswith('django-insecure-'):errors.append('Configure a strong unique secret')
        if not settings.ALLOWED_HOSTS or '*' in settings.ALLOWED_HOSTS:errors.append('Configure explicit allowed hosts')
        if settings.DATABASES['default']['ENGINE']!='django.db.backends.postgresql':errors.append('Configure PostgreSQL')
        if settings.CACHES['default']['BACKEND']!='django.core.cache.backends.redis.RedisCache':errors.append('Configure shared Redis login throttle')
        if not all((settings.SESSION_COOKIE_SECURE,settings.CSRF_COOKIE_SECURE,settings.SECURE_SSL_REDIRECT)):errors.append('Enable HTTPS and secure cookies')
        if settings.LIGHT_EMAIL_ENABLED:
            if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:errors.append('Configure SMTP credentials')
            if settings.EMAIL_USE_SSL==settings.EMAIL_USE_TLS:errors.append('Select exactly one SMTP TLS mode')
        if errors:raise CommandError('; '.join(errors))
        self.stdout.write(self.style.SUCCESS('Production configuration checks passed. Verify infrastructure separately.'))
