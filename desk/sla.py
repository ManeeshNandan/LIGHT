from datetime import timedelta
from django.db.models import Q
from django.conf import settings
from .models import TeamSLAPolicy,SLAEscalation,Profile,Notification,EmailOutbox

DEFAULT_ATTENDANCE={'critical':(5,15),'high':(15,30),'normal':(30,60),'low':(60,120)}
def snapshot(team,priority,fallback_hours):
    p=TeamSLAPolicy.objects.filter(team=team,priority=priority).first()
    if p:
        return p.resolution_hours,{'ack':p.acknowledgement_minutes,'attend':p.attendance_minutes,'manager':p.manager_delay_minutes,'head':p.head_delay_minutes,'cio':p.cio_delay_minutes}
    ack,attend=DEFAULT_ATTENDANCE[priority]
    return fallback_hours,{'ack':min(ack,fallback_hours*60),'attend':min(attend,fallback_hours*60),'manager':15,'head':30,'cio':60}

def milestones(t):
    if not t.attendance_policy:return []
    return [('acknowledgement',t.created+timedelta(minutes=t.attendance_policy['ack']),t.acknowledged_at),('attendance',t.created+timedelta(minutes=t.attendance_policy['attend']),t.attended_at),('resolution',t.created+timedelta(hours=t.sla_hours),t.resolved_at)]

def escalate(t,now):
    # Caller owns ticket row lock. Preserve original deadlines on transfer.
    for milestone,due,completed in milestones(t):
        if completed is not None:continue
        # One advance warning per milestone; never send a warning after breach.
        lead=min(15,max(1,int((due-t.created).total_seconds()/60)//3))
        if due-timedelta(minutes=lead)<=now<due and t.team_id:
            recipients=Profile.objects.filter(team_id=t.team_id,role__in=['agent','supervisor'],user__is_active=True)
            if t.assignee_id:recipients=recipients.filter(Q(user_id=t.assignee_id)|Q(role='supervisor'))
            if recipients.exists():
                event,created=SLAEscalation.objects.get_or_create(ticket=t,milestone=milestone,level='warning')
                if created:
                    for p in recipients:
                        n=Notification.objects.create(recipient=p.user,ticket=t,message=milestone.title()+' SLA approaching')
                        if settings.LIGHT_EMAIL_ENABLED and p.email_notifications:EmailOutbox.objects.create(notification=n)
        for role,delay in [('supervisor',0),('manager',t.attendance_policy['manager']),('head',t.attendance_policy['head']),('cio',t.attendance_policy['cio'])]:
            if now<due+timedelta(minutes=delay):continue
            q=Q(role=role)
            if role in ('supervisor','manager'):
                if not t.team_id:continue
                q &= Q(team_id=t.team_id)
            recipients=list(Profile.objects.filter(q,user__is_active=True).values_list('user_id',flat=True))
            if not recipients:continue
            event,created=SLAEscalation.objects.get_or_create(ticket=t,milestone=milestone,level=role)
            if not created:continue
            for uid in recipients:
                n=Notification.objects.create(recipient_id=uid,ticket=t,message=milestone.title()+' SLA exceeded — '+role)
                if settings.LIGHT_EMAIL_ENABLED and Profile.objects.filter(user_id=uid,email_notifications=True).exists():EmailOutbox.objects.create(notification=n)
            if not t.escalated_at:
                t.escalated_at=now;t.save(update_fields=['escalated_at'])
