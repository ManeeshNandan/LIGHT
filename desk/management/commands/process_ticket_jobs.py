from datetime import timedelta
from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from desk.models import EmailOutbox, Ticket, Profile, Notification, TicketDependency
from django.db.models import Q
from desk.views import scope, DEFAULT_SLA
from desk.sla import escalate
class Command(BaseCommand):
    help='Escalate overdue tickets and process a bounded batch of email notifications.'
    def handle(self,*args,**kwargs):
        now=timezone.now()
        for pk in Ticket.objects.exclude(status__in=['resolved','closed']).exclude(attendance_policy={}).values_list('pk',flat=True).iterator():
            with transaction.atomic():
                t=Ticket.objects.select_for_update().exclude(status__in=['resolved','closed']).filter(pk=pk).first()
                if t:escalate(t,now)
        # Older tickets retain the original resolution-only escalation behavior.
        for pk in Ticket.objects.exclude(status__in=['resolved','closed']).filter(attendance_policy={},escalated_at__isnull=True,created__lte=now-timedelta(hours=1)).values_list('pk',flat=True).iterator():
            with transaction.atomic():
                t=Ticket.objects.select_for_update().filter(pk=pk,escalated_at__isnull=True).exclude(status__in=['resolved','closed']).first()
                if not t or now<t.created+timedelta(hours=t.sla_hours or DEFAULT_SLA[t.priority]):continue
                recipients=Profile.objects.filter(role__in=['admin','cio','head'],user__is_active=True)
                if t.team_id:recipients=recipients | Profile.objects.filter(team=t.team,role__in=['manager','supervisor'],user__is_active=True)
                for p in recipients.distinct():
                    n=Notification.objects.create(recipient=p.user,ticket=t,message='Resolution SLA exceeded')
                    if settings.LIGHT_EMAIL_ENABLED and p.email_notifications:EmailOutbox.objects.create(notification=n)
                t.escalated_at=now;t.save(update_fields=['escalated_at'])
        # Lock ticket first, matching dependency_action lock order.
        for tid in TicketDependency.objects.filter(completed_at__isnull=True,reminded_at__isnull=True,due_at__lte=now).values_list('ticket_id',flat=True).distinct().iterator():
            with transaction.atomic():
                t=Ticket.objects.select_for_update().exclude(status__in=['resolved','closed']).filter(pk=tid).first()
                if not t:continue
                for item in t.dependencies.filter(completed_at__isnull=True,reminded_at__isnull=True,due_at__lte=now):
                    recipients=Profile.objects.filter(user__is_active=True).filter(Q(role__in=['head','admin'])|Q(team_id=t.team_id,role__in=['agent','manager','supervisor'],team_id__isnull=False))
                    for p in recipients:
                        n=Notification.objects.create(recipient=p.user,ticket=t,message='Dependency follow-up overdue')
                        if settings.LIGHT_EMAIL_ENABLED and p.email_notifications:EmailOutbox.objects.create(notification=n)
                    item.reminded_at=now;item.save(update_fields=['reminded_at'])
        if not settings.LIGHT_EMAIL_ENABLED:return
        for pk in list(EmailOutbox.objects.filter(state='queued',next_attempt__lte=now).order_by('next_attempt').values_list('pk',flat=True)[:50]):
            with transaction.atomic():
                job=EmailOutbox.objects.select_for_update().filter(pk=pk,state='queued',next_attempt__lte=now).first()
                if not job:continue
                n=job.notification
                p=Profile.objects.filter(user=n.recipient,user__is_active=True).first()
                if not p or not p.email_notifications or not p.user.email or not scope(p).filter(pk=n.ticket_id).exists():
                    job.state='cancelled';job.save(update_fields=['state']);continue
                job.attempts+=1
                try:
                    sent=send_mail('LIGHT: ticket notification','A ticket in your service desk has an update. Sign in to LIGHT to review it.',settings.DEFAULT_FROM_EMAIL,[p.user.email],fail_silently=False)
                    if sent!=1:raise RuntimeError('Mail not accepted')
                    job.state='sent';job.sent_at=timezone.now();job.last_error=''
                except Exception as exc:
                    job.last_error=type(exc).__name__[:120]
                    job.state='failed' if job.attempts>=5 else 'queued'
                    job.next_attempt=timezone.now()+timedelta(minutes=2**job.attempts)
                job.save()
