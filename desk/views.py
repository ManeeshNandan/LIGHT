import json
from datetime import timedelta
from django.utils import timezone
from django.http import JsonResponse, HttpResponse, FileResponse
from io import BytesIO
import csv
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q
from .models import Ticket,Profile,Reply,Audit,ITTeam,Transfer,Assignment,SLAPolicy,Notification,Attachment,Category,EmailOutbox,TicketLink,StatusRestriction,ReopenEvent
from .sla import snapshot, milestones
from .specifications import validate_specifications
from django.views.decorators.cache import never_cache

def profile(request):
    if not request.user.is_authenticated or not request.user.is_active: return None
    return Profile.objects.filter(user=request.user).first()
def scope(p):
    q=Ticket.objects.all()
    if p.role in ('admin','cio','head'): return q
    if p.role in ('agent','manager','supervisor'): return q.filter(team_id=p.team_id) if p.team_id else q.none()
    return q.filter(department=p.department,origin='request') if p.role=='employee' else q.none()
def payload(request):
    try:
        d=json.loads(request.body)
        return d if isinstance(d,dict) else {}
    except (ValueError,UnicodeError): return {}
DEFAULT_SLA={'low':72,'normal':24,'high':8,'critical':2}
def sla_for(priority):
    return SLAPolicy.objects.filter(priority=priority).values_list('hours',flat=True).first() or DEFAULT_SLA[priority]
def notify(t,actor,message,internal=False):
    q=Q(team=t.team,role__in=['agent','manager','supervisor']) if t.team_id else Q(pk__in=[])
    if not internal and t.origin=='request':q|=Q(department=t.department,role='employee')
    ids=Profile.objects.filter(q,user__is_active=True).exclude(user=actor).values_list('user_id','email_notifications')
    for i,email_enabled in ids:
        n=Notification.objects.create(recipient_id=i,ticket=t,message=message)
        from django.conf import settings
        if settings.LIGHT_EMAIL_ENABLED and not internal and email_enabled:EmailOutbox.objects.create(notification=n)
def allowed_status(previous,current):
    return previous==current or not StatusRestriction.objects.filter(previous=previous,current=current).exists()

def related_tickets(p,t):
    links=TicketLink.objects.filter(Q(left=t)|Q(right=t))
    return scope(p).filter(Q(pk__in=links.values('left_id'))|Q(pk__in=links.values('right_id'))).exclude(pk=t.pk).order_by('-created','pk')

def record(t):
    due=t.created+timedelta(hours=t.sla_hours or DEFAULT_SLA[t.priority])
    return {'id':str(t.id),'reference':t.reference,'revision':t.revision,'origin':t.origin,'reopen_count':t.reopen_count,'acknowledged_at':t.acknowledged_at,'attended_at':t.attended_at,'sla_milestones':[{'name':name,'due':deadline,'completed':done} for name,deadline,done in milestones(t)],'resolution_reason':t.resolution_reason,'title':t.title,'category':t.category.name if t.category_id else None,'description':t.description,'status':t.status,'priority':t.priority,'department':t.department.name,'team':t.team.name if t.team_id else None,'assignee':t.assignee_id,'created':t.created,'rating':t.rating,'first_response_at':t.first_response_at,'escalated_at':t.escalated_at,'resolved_at':t.resolved_at,'due':due,'overdue':t.status not in ('resolved','closed') and timezone.now()>due}
@require_http_methods(['GET','POST'])
@transaction.atomic
def tickets(request):
    p=profile(request)
    if not p:return JsonResponse({'error':'Authentication required'},status=403)
    if request.method=='GET':
        return JsonResponse({'tickets':[record(t) for t in scope(p).select_related('department','team','category').order_by('-created')[:200]]})
    d=payload(request)
    title=d.get('title'); body=d.get('description'); priority=d.get('priority','normal')
    if not isinstance(title,str) or not title.strip() or len(title)>150 or not isinstance(body,str) or not body.strip() or len(body)>10000 or priority not in ['low','normal','high','critical']:
        return JsonResponse({'error':'Invalid ticket'},status=400)
    if p.role=='cio':return JsonResponse({'error':'Read only'},status=403)
    dest=d.get('team')
    if not isinstance(dest,int) or isinstance(dest,bool):return JsonResponse({'error':'Destination required'},status=400)
    target=ITTeam.objects.filter(pk=dest,active=True).first()
    if not target:return JsonResponse({'error':'Invalid destination'},status=400)
    category=None
    if d.get('category') is not None:
        if type(d['category']) is not int:return JsonResponse({'error':'Invalid category'},status=400)
        category=Category.objects.filter(pk=d['category'],active=True).first()
        if not category:return JsonResponse({'error':'Invalid category'},status=400)
    try:specifications=validate_specifications(category,d.get('specifications',{}))
    except ValueError as exc:return JsonResponse({'error':str(exc)},status=400)
    origin=d.get('origin','request')
    if not isinstance(origin,str) or origin not in ('request','self','monitoring','preventive'):return JsonResponse({'error':'Invalid ticket origin'},status=400)
    if origin!='request' and p.role not in ('agent','supervisor','manager','head','admin'):return JsonResponse({'error':'IT staff only'},status=403)
    if origin!='request' and p.role in ('agent','supervisor','manager') and target.pk!=p.team_id:return JsonResponse({'error':'Internal tickets must target your own IT team'},status=403)
    self_assign=d.get('self_assign',False)
    if type(self_assign) is not bool:return JsonResponse({'error':'Invalid self-assignment flag'},status=400)
    if self_assign and (origin=='request' or p.role not in ('agent','supervisor','manager') or p.team_id!=target.pk):return JsonResponse({'error':'Self-assignment requires your own internal IT team'},status=403)
    hours,policy=snapshot(target,priority,sla_for(priority))
    t=Ticket.objects.create(category=category,title=title.strip(),description=body,priority=priority,department=p.department,team=target,creator=request.user,sla_hours=hours,attendance_policy=policy,specifications=specifications,origin=origin,assignee=request.user if self_assign else None,status='assigned' if self_assign else 'open')
    if self_assign:Assignment.objects.create(ticket=t,actor=request.user,current=request.user)
    notify(t,request.user,'New ticket')
    return JsonResponse(record(t),status=201)
@require_http_methods(['GET','POST'])
@transaction.atomic
def detail(request,pk):
    p=profile(request)
    if not p:return JsonResponse({'error':'Authentication required'},status=403)
    t=scope(p).select_for_update().filter(pk=pk).first()
    if not t:return JsonResponse({'error':'Not found'},status=404)
    if request.method=='POST':
        if p.role=='cio':return JsonResponse({'error':'Read only'},status=403)
        d=payload(request); body=d.get('reply',''); status=d.get('status',t.status)
        if 'revision' in d:
            if type(d['revision']) is not int or d['revision']<0:return JsonResponse({'error':'Invalid revision'},status=400)
            if d['revision']!=t.revision:return JsonResponse({'error':'Ticket changed. Reload before saving.'},status=409)
        if not isinstance(body,str) or len(body)>10000 or status not in Ticket.Status.values:
            return JsonResponse({'error':'Invalid update'},status=400)
        manage=p.role in ('admin','head') or (p.role in ('agent','manager','supervisor') and p.team_id and t.team_id==p.team_id)
        reopening=t.status in ('resolved','closed') and status not in ('resolved','closed')
        reopen=p.role=='employee' and reopening and status=='open' and bool(body.strip())
        if (status!=t.status and not reopen or 'team' in d or 'assignee' in d) and not manage:return JsonResponse({'error':'Forbidden'},status=403)
        if not allowed_status(t.status,status):return JsonResponse({'error':'Status transition blocked by policy'},status=400)
        internal=d.get('internal',False)
        if type(internal) is not bool:return JsonResponse({'error':'Invalid note flag'},status=400)
        if internal and not manage:return JsonResponse({'error':'Forbidden'},status=403)
        if reopening and (not body.strip() or internal or len(body.strip())>2000):return JsonResponse({'error':'A public reopening reason of up to 2000 characters is required'},status=400)
        rating=d.get('rating')
        if 'rating' in d and (p.role!='employee' or t.status not in ('resolved','closed') or status!=t.status or type(rating) is not int or not 1<=rating<=5):return JsonResponse({'error':'Invalid feedback'},status=400)
        reason=d.get('resolution_reason','')
        if not isinstance(reason,str) or len(reason)>2000:return JsonResponse({'error':'Invalid resolution reason'},status=400)
        if 'resolution_reason' in d and not manage:return JsonResponse({'error':'Forbidden'},status=403)
        if status!=t.status and status in ('resolved','closed') and not reason.strip():return JsonResponse({'error':'Resolution or closure reason required'},status=400)
        if status=='hold' and t.status!='hold' and (not manage or not body.strip() or internal):return JsonResponse({'error':'A public hold reason is required'},status=400)
        if status in ('resolved','closed') and status!=t.status and t.dependencies.filter(completed_at__isnull=True).exists():return JsonResponse({'error':'Complete outstanding dependencies before resolution'},status=400)
        target=t.team
        if 'team' in d:
            if type(d['team']) is not int:return JsonResponse({'error':'Invalid team'},status=400)
            target=ITTeam.objects.filter(pk=d['team'],active=True).first()
            if not target:return JsonResponse({'error':'Invalid team'},status=400)
        assignee=t.assignee_id if target==t.team else None
        if 'assignee' in d:
            if p.role not in ('admin','head','manager','supervisor'):return JsonResponse({'error':'Forbidden'},status=403)
            assignee=d['assignee']
            if assignee is not None and (type(assignee) is not int or not Profile.objects.filter(user_id=assignee,team=target,role__in=['agent','manager','supervisor'],user__is_active=True).exists()):return JsonResponse({'error':'Invalid technician'},status=400)
        milestone=d.get('milestone')
        if milestone is not None and (not manage or milestone not in ('acknowledge','attend') or t.status in ('resolved','closed')):return JsonResponse({'error':'Invalid or unauthorized milestone'},status=400)
        milestone_changed=False
        if milestone is not None:
            stamp=timezone.now()
            if not t.acknowledged_at:t.acknowledged_at=stamp;milestone_changed=True
            if milestone=='attend' and not t.attended_at:t.attended_at=stamp;milestone_changed=True
            if milestone_changed:
                t.save(update_fields=['acknowledged_at','attended_at'])
                Reply.objects.create(ticket=t,author=request.user,body='IT '+('attendance started' if milestone=='attend' else 'acknowledged ticket'),internal=False)
        changed=status!=t.status or target!=t.team or assignee!=t.assignee_id or milestone_changed
        if target!=t.team:
            Transfer.objects.create(ticket=t,actor=request.user,previous=t.team,current=target)
        if assignee!=t.assignee_id:
            Assignment.objects.create(ticket=t,actor=request.user,previous_id=t.assignee_id,current_id=assignee)
        if manage:
            t.team=target;t.assignee_id=assignee;t.save(update_fields=['team','assignee'])
        if 'rating' in d:
            t.rating=rating;t.save(update_fields=['rating'])
        if reopening:
            ReopenEvent.objects.create(ticket=t,actor=request.user,previous_status=t.status,reason=body.strip(),previous_resolution=t.resolution_reason,previous_resolved_at=t.resolved_at)
            t.reopen_count+=1
            t.rating=None
            t.save(update_fields=['reopen_count','rating'])
        if status!=t.status:
            Audit.objects.create(ticket=t,actor=request.user,previous=t.status,current=status)
            t.status=status
            if status in ('resolved','closed'):
                t.resolved_at=t.resolved_at or timezone.now()
            else:
                t.resolved_at=None
                t.rating=None
            if status in ('resolved','closed'):
                t.resolution_reason=reason.strip()
                Reply.objects.create(ticket=t,author=request.user,body='Resolution / closure: '+t.resolution_reason,internal=False)
                if t.first_response_at is None:
                    t.first_response_at=timezone.now();t.save(update_fields=['first_response_at'])
            else:t.resolution_reason=''
            t.save(update_fields=['status','resolved_at','resolution_reason','rating'])
        if body.strip():
            if manage and not internal and t.first_response_at is None:
                t.first_response_at=timezone.now();t.save(update_fields=['first_response_at'])
            Reply.objects.create(ticket=t,author=request.user,body=body,internal=internal)
            notify(t,request.user,'New internal note' if internal else 'New reply',internal=internal)
        if changed:notify(t,request.user,'Ticket reopened' if reopening else ('Ticket placed on hold' if status=='hold' else 'Ticket updated'))
        if reopening:
            from django.conf import settings
            for uid in Profile.objects.filter(role='head',user__is_active=True).exclude(user=request.user).values_list('user_id',flat=True):
                n=Notification.objects.create(recipient_id=uid,ticket=t,message='Ticket reopened')
                if settings.LIGHT_EMAIL_ENABLED and Profile.objects.filter(user_id=n.recipient_id,email_notifications=True).exists():EmailOutbox.objects.create(notification=n)
        if changed or body.strip() or 'rating' in d:
            t.revision+=1;t.save(update_fields=['revision'])
    replies=t.replies.all()
    if p.role=='employee':replies=replies.filter(internal=False)
    data={**record(t),'replies':list(replies.order_by('created').values('author__username','body','created','internal'))}
    data['specifications']=t.specifications
    data['reopen_history']=list(t.reopen_events.order_by('created').values('previous_status','reason','previous_resolution','previous_resolved_at','created'))
    data['related_tickets']=[{'id':str(row.pk),'reference':row.reference,'title':row.title,'status':row.status} for row in related_tickets(p,t)[:100]]
    if p.role!='employee':data['dependencies']=list(t.dependencies.order_by('created').values('id','kind','responsible','reason','due_at','completed_at','completion_notes'))
    else:data['pending_dependencies']=t.dependencies.filter(completed_at__isnull=True).count()
    data['attachments']=list(t.attachments.order_by('created').values('id','name','size','created'))
    if p.role!='employee':
        data['transfers']=list(t.transfers.order_by('created').values('previous__name','current__name','actor__username','created'))
        data['assignments']=list(t.assignments.order_by('created').values('previous__username','current__username','actor__username','created'))
        data['status_history']=list(Audit.objects.filter(ticket=t).order_by('created').values('previous','current','actor__username','created'))
    return JsonResponse(data)

@require_http_methods(['GET'])
def teams(request):
    p=profile(request)
    if not p:return JsonResponse({'error':'Authentication required'},status=403)
    return JsonResponse({'teams':list(ITTeam.objects.filter(active=True).values('id','name'))})
@require_http_methods(['GET'])
def insights(request):
    p=profile(request)
    if not p or p.role not in ('manager','supervisor','head','cio','admin'):return JsonResponse({'error':'Forbidden'},status=403)
    from django.db.models import Count
    q=scope(p)
    completed=[t for t in q.filter(status__in=['resolved','closed'],resolved_at__isnull=False).only('created','resolved_at','sla_hours','priority')]
    durations=[(t.resolved_at-t.created).total_seconds()/3600 for t in completed]
    met=sum(h<=(t.sla_hours or DEFAULT_SLA[t.priority]) for t,h in zip(completed,durations))
    from django.db.models import Avg, F, ExpressionWrapper, DurationField
    avg=q.filter(first_response_at__isnull=False).aggregate(value=Avg(ExpressionWrapper(F('first_response_at')-F('created'),output_field=DurationField())))['value']
    return JsonResponse({'mean_first_response_hours':round(avg.total_seconds()/3600,2) if avg is not None else None,'measured_responses':q.filter(first_response_at__isnull=False).count(),'escalated':q.filter(escalated_at__isnull=False).count(),'measured_resolutions':len(completed),'mean_resolution_hours':round(sum(durations)/len(durations),2) if durations else None,'sla_compliance':round(100*met/len(completed),2) if completed else None,'total':q.count(),'by_status':list(q.values('status').annotate(count=Count('id'))),'by_team':list(q.values('team__name','status').annotate(count=Count('id'))),'by_assignee':list(q.values('assignee__username','status').annotate(count=Count('id')))})

@require_http_methods(['GET','POST'])
def sla_policies(request):
    p=profile(request)
    if not p or p.role!='admin':return JsonResponse({'error':'Forbidden'},status=403)
    if request.method=='POST':
        d=payload(request)
        if set(d)!=set(DEFAULT_SLA) or any(type(v) is not int or not 1<=v<=8760 for v in d.values()):return JsonResponse({'error':'Invalid SLA hours'},status=400)
        with transaction.atomic():
            for priority,hours in d.items():SLAPolicy.objects.update_or_create(priority=priority,defaults={'hours':hours})
    return JsonResponse({p:sla_for(p) for p in DEFAULT_SLA})
@require_http_methods(['GET','POST'])
@never_cache
def notifications(request):
    p=profile(request)
    if not p:return JsonResponse({'error':'Forbidden'},status=403)
    q=Notification.objects.filter(recipient=request.user,ticket__in=scope(p))
    if request.method=='POST':
        d=payload(request)
        if d.get('all') is True:q.filter(read=False).update(read=True)
        else:
            if type(d.get('id')) is not int:return JsonResponse({'error':'Invalid notification'},status=400)
            if not q.filter(pk=d['id']).update(read=True):return JsonResponse({'error':'Not found'},status=404)
    return JsonResponse({'unread':q.filter(read=False).count(),'browser_enabled':p.browser_notifications,'notifications':list(q.order_by('-created','-pk').values('id','ticket_id','message','created','read')[:100])})

@require_http_methods(['POST'])
def upload_attachment(request,pk):
    p=profile(request)
    if not p or p.role=='cio':return JsonResponse({'error':'Forbidden'},status=403)
    t=scope(p).filter(pk=pk).first()
    if not t:return JsonResponse({'error':'Not found'},status=404)
    f=request.FILES.get('file')
    if not f or not 0<f.size<=2*1024*1024:return JsonResponse({'error':'Maximum file size 2 MiB'},status=400)
    name=f.name.replace('\\','/').split('/')[-1][:180]
    content=f.read()
    allowed=(name.lower().endswith('.png') and content.startswith(b'\x89PNG\r\n\x1a\n')) or (name.lower().endswith(('.jpg','.jpeg')) and content.startswith(b'\xff\xd8\xff')) or (name.lower().endswith('.pdf') and content.startswith(b'%PDF-'))
    if not allowed:return JsonResponse({'error':'Only PNG, JPEG and PDF accepted'},status=400)
    with transaction.atomic():
        t=scope(p).select_for_update().filter(pk=pk).first()
        if not t:return JsonResponse({'error':'Not found'},status=404)
        if t.attachments.count()>=10:return JsonResponse({'error':'Maximum ten attachments per ticket'},status=400)
        a=Attachment.objects.create(ticket=t,uploader=request.user,name=name,content=content,size=len(content))
        notify(t,request.user,'Attachment added')
    return JsonResponse({'id':a.id,'name':a.name,'size':a.size},status=201)
@require_http_methods(['GET'])
def download_attachment(request,pk,aid):
    p=profile(request)
    if not p:return JsonResponse({'error':'Forbidden'},status=403)
    a=Attachment.objects.filter(pk=aid,ticket_id=pk,ticket__in=scope(p)).first()
    if not a:return JsonResponse({'error':'Not found'},status=404)
    response=FileResponse(BytesIO(bytes(a.content)),as_attachment=True,filename=a.name,content_type='application/octet-stream')
    response['Cache-Control']='private, no-store'
    response['X-Content-Type-Options']='nosniff'
    return response
@require_http_methods(['GET'])
def export_tickets(request):
    p=profile(request)
    if not p or p.role not in ('manager','supervisor','head','cio','admin'):return JsonResponse({'error':'Forbidden'},status=403)
    def safe(v):
        s=str(v or '')
        return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s
    response=HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition']='attachment; filename="light-tickets.csv"'
    response['Cache-Control']='private, no-store'
    response.write('\ufeff')
    writer=csv.writer(response)
    writer.writerow(['Ticket','Subject','Department','IT team','Priority','Status','Created','Resolved','Rating'])
    for t in scope(p).select_related('department','team').order_by('-created').iterator():
        writer.writerow([safe(v) for v in (t.id,t.title,t.department.name,t.team.name if t.team else '',t.priority,t.status,t.created,t.resolved_at,t.rating)])
    return response

@require_http_methods(['GET','POST'])
def categories(request):
    p=profile(request)
    if not p:return JsonResponse({'error':'Forbidden'},status=403)
    if request.method=='POST':
        if p.role!='admin':return JsonResponse({'error':'Forbidden'},status=403)
        name=payload(request).get('name')
        if not isinstance(name,str) or not name.strip() or len(name.strip())>120:return JsonResponse({'error':'Invalid category'},status=400)
        Category.objects.get_or_create(name=name.strip())
    return JsonResponse({'categories':list(Category.objects.filter(active=True).order_by('name').values('id','name'))})

@require_http_methods(['GET'])
def similar_tickets(request):
    p=profile(request)
    if not p:return JsonResponse({'error':'Authentication required'},status=403)
    term=request.GET.get('subject','').strip()[:150]
    if len(term)<4:return JsonResponse({'matches':[]})
    q=scope(p).exclude(status__in=['resolved','closed']).filter(title__iexact=term)
    return JsonResponse({'matches':[{'id':str(t.pk),'reference':t.reference,'title':t.title,'status':t.get_status_display()} for t in q.order_by('-created')[:5]]})

@require_http_methods(['POST'])
@transaction.atomic
def bulk_tickets(request):
    import uuid
    p=profile(request)
    if not p or p.role not in ('manager','supervisor','head','admin'):return JsonResponse({'error':'Forbidden'},status=403)
    d=payload(request)
    ids=d.get('ids')
    action=d.get('action')
    if not isinstance(ids,list) or not 1<=len(ids)<=25 or not all(isinstance(i,str) for i in ids):return JsonResponse({'error':'Select 1–25 tickets'},status=400)
    try:keys=set(uuid.UUID(i) for i in ids)
    except ValueError:return JsonResponse({'error':'Invalid ticket reference'},status=400)
    rows=list(scope(p).select_for_update().filter(pk__in=keys).order_by('pk'))
    if len(rows)!=len(keys):return JsonResponse({'error':'One or more tickets are unavailable'},status=404)
    if any(t.status in ('resolved','closed') for t in rows):return JsonResponse({'error':'Only active tickets can be changed in bulk'},status=400)
    if action=='assign':
        uid=d.get('assignee')
        if uid is not None and (type(uid) is not int or any(not t.team_id or not Profile.objects.filter(user_id=uid,team_id=t.team_id,role__in=['agent','manager','supervisor'],user__is_active=True).exists() for t in rows)):return JsonResponse({'error':'Technician must belong to every selected IT team'},status=400)
        if 'assignee' not in d:return JsonResponse({'error':'Select technician'},status=400)
    elif action=='status':
        status=d.get('status')
        if status not in ('open','assigned','progress','waiting'):return JsonResponse({'error':'Invalid bulk status'},status=400)
        if any(not allowed_status(t.status,status) for t in rows):return JsonResponse({'error':'Status transition blocked by policy'},status=400)
    elif action=='escalate':
        reason=d.get('reason')
        if not isinstance(reason,str) or not reason.strip() or len(reason)>1000:return JsonResponse({'error':'Escalation reason required (max 1000 characters)'},status=400)
    else:return JsonResponse({'error':'Invalid action'},status=400)
    changed=0
    for t in rows:
        if action=='assign':
            if t.assignee_id==uid:continue
            Assignment.objects.create(ticket=t,actor=request.user,previous_id=t.assignee_id,current_id=uid)
            t.assignee_id=uid;t.save(update_fields=['assignee'])
            notify(t,request.user,'Ticket assignment updated')
        elif action=='status':
            if t.status==status:continue
            Audit.objects.create(ticket=t,actor=request.user,previous=t.status,current=status)
            t.status=status;t.save(update_fields=['status'])
            notify(t,request.user,'Ticket status updated')
        else:
            if t.escalated_at:continue
            t.escalated_at=timezone.now();t.save(update_fields=['escalated_at'])
            Reply.objects.create(ticket=t,author=request.user,body='Manual escalation: '+reason.strip(),internal=True)
            recipients=Profile.objects.filter(user__is_active=True).filter(Q(role__in=['cio','admin','head'])|Q(role__in=['manager','supervisor'],team_id=t.team_id,team_id__isnull=False)).exclude(user=request.user)
            from django.conf import settings
            for member in recipients:
                n=Notification.objects.create(recipient=member.user,ticket=t,message='Manager escalated ticket')
                if settings.LIGHT_EMAIL_ENABLED and Profile.objects.filter(user_id=n.recipient_id,email_notifications=True).exists():EmailOutbox.objects.create(notification=n)
        t.revision+=1;t.save(update_fields=['revision'])
        changed+=1
    return JsonResponse({'changed':changed,'selected':len(rows)})

@require_http_methods(['POST'])
@transaction.atomic
def link_ticket(request,pk):
    import uuid
    p=profile(request)
    if not p or p.role not in ('agent','manager','supervisor','head','admin'):return JsonResponse({'error':'Forbidden'},status=403)
    raw=payload(request).get('reference')
    if not isinstance(raw,str) or len(raw)>40:return JsonResponse({'error':'Invalid ticket reference'},status=400)
    try:other=uuid.UUID(raw.strip().upper().removeprefix('LGT-'))
    except ValueError:return JsonResponse({'error':'Invalid ticket reference'},status=400)
    if other==pk:return JsonResponse({'error':'Cannot link a ticket to itself'},status=400)
    rows=list(scope(p).select_for_update().filter(pk__in=[pk,other]).order_by('pk'))
    if len(rows)!=2:return JsonResponse({'error':'Ticket unavailable'},status=404)
    link,created=TicketLink.objects.get_or_create(left=rows[0],right=rows[1],defaults={'actor':request.user})
    if created:
        for t in rows:
            t.revision+=1;t.save(update_fields=['revision'])
    return JsonResponse({'linked':True,'created':created})

from django.views.decorators.cache import never_cache

@never_cache
@require_http_methods(['GET'])
def operational_health(request):
    p=profile(request)
    if not p or p.role!='admin':return JsonResponse({'error':'Forbidden'},status=403)
    from django.db import connection
    from django.db.models import Count
    from django.conf import settings
    with connection.cursor() as cursor:
        cursor.execute('SELECT 1')
        cursor.fetchone()
    counts=dict(EmailOutbox.objects.values_list('state').annotate(n=Count('pk')))
    return JsonResponse({'database':'reachable','email_enabled':settings.LIGHT_EMAIL_ENABLED,'outbox':{state:counts.get(state,0) for state in ('queued','sent','failed','cancelled')},'escalated_active':Ticket.objects.exclude(status__in=['resolved','closed']).filter(escalated_at__isnull=False).count()})

@never_cache
@require_http_methods(['GET'])
def operational_health_page(request):
    p=profile(request)
    if not p or p.role!='admin':return HttpResponse('Forbidden',status=403)
    from django.shortcuts import render
    from django.db.models import Count
    from django.conf import settings
    from .models import Branding
    counts=dict(EmailOutbox.objects.values_list('state').annotate(n=Count('pk')))
    return render(request,'desk/health.html',{'profile':p,'brand':Branding.objects.filter(pk=1).first(),'outbox':{state:counts.get(state,0) for state in ('queued','sent','failed','cancelled')},'email_enabled':settings.LIGHT_EMAIL_ENABLED,'escalated_active':Ticket.objects.exclude(status__in=['resolved','closed']).filter(escalated_at__isnull=False).count()})
