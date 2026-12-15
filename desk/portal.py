from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone
from datetime import timedelta
from django.utils.dateparse import parse_date
from django.http import HttpResponseForbidden, HttpResponse
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
from hashlib import sha256
from django.conf import settings
from .models import Ticket, ITTeam, Category, Profile, Notification, Audit, TicketTemplate, ReplyTemplate
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from .models import Branding
from .views import profile, scope, related_tickets, allowed_status
from .sla import milestones
from .specifications import field_schema
class EmployeeLogin(LoginView):
    template_name='desk/login.html'
    redirect_authenticated_user=False
    def post(self,request,*args,**kwargs):
        ip=request.META.get('REMOTE_ADDR','unknown')
        key='light-login-'+sha256(ip.encode()).hexdigest()
        if cache.add(key,1,timeout=300):
            count=1
        else:
            try:count=cache.incr(key)
            except ValueError:
                cache.add(key,1,timeout=300);count=1
        if count>20:return HttpResponse('Too many sign-in attempts. Try again in five minutes.',status=429)
        username=request.POST.get('username','').strip().casefold()[:150]
        if username:
            account_key='light-account-'+sha256(username.encode()).hexdigest()
            if cache.add(account_key,1,timeout=300):attempts=1
            else:
                try:attempts=cache.incr(account_key)
                except ValueError:cache.add(account_key,1,timeout=300);attempts=1
            if attempts>10:return HttpResponse('Too many sign-in attempts. Try again in five minutes.',status=429)
        return super().post(request,*args,**kwargs)
    def get_success_url(self):return reverse_lazy('workspace')
    def get_context_data(self,**kwargs):
        ctx=super().get_context_data(**kwargs)
        ctx['brand']=Branding.objects.filter(pk=1).first()
        return ctx
    def form_valid(self,form):
        from .models import Profile
        if not Profile.objects.filter(user=form.get_user()).exists():
            form.add_error(None,'No employee profile is assigned to this account.')
            return self.form_invalid(form)
        return super().form_valid(form)
@never_cache
@login_required(login_url='/login/')
def workspace(request):
    p=profile(request)
    if not p:return redirect('/login/')
    q=scope(p)
    start=request.GET.get('start','');end=request.GET.get('end','')
    try:
        if start and parse_date(start):q=q.filter(created__date__gte=parse_date(start))
        if end and parse_date(end):q=q.filter(created__date__lte=parse_date(end))
    except ValueError:pass
    stats=q.aggregate(total=Count('pk'),active=Count('pk',filter=~Q(status__in=['resolved','closed'])),resolved=Count('pk',filter=Q(status__in=['resolved','closed'])),unassigned=Count('pk',filter=Q(assignee__isnull=True)&~Q(status__in=['resolved','closed'])))
    teams=list(q.values('team__name').annotate(total=Count('pk'),resolved=Count('pk',filter=Q(status__in=['resolved','closed']))).order_by('team__name')) if p.role in ('manager','supervisor','head','cio','admin') else []
    members=list(q.values('assignee__username').annotate(total=Count('pk'),resolved=Count('pk',filter=Q(status__in=['resolved','closed']))).order_by('assignee__username')) if p.role in ('manager','supervisor','head','cio','admin') else []
    status_counts=dict(q.values_list('status').annotate(n=Count('pk')))
    priority_counts=dict(q.values_list('priority').annotate(n=Count('pk')))
    today=timezone.localdate()
    dates=[today-timedelta(days=i) for i in range(6,-1,-1)]
    daily=dict(q.filter(created__date__gte=dates[0],created__date__lte=today).annotate(day=TruncDate('created')).values_list('day').annotate(n=Count('pk')))
    grouping=members if p.role in ('manager','supervisor') else list(q.values('team__name').annotate(total=Count('pk'),resolved=Count('pk',filter=Q(status__in=['resolved','closed']))).order_by('team__name'))
    key='assignee__username' if p.role in ('manager','supervisor') else 'team__name'
    chart_data={'status':[[label,status_counts.get(value,0)] for value,label in Ticket.Status.choices],'priority':[[value.title(),priority_counts.get(value,0)] for value in ('low','normal','high','critical')],'trend':[[day.strftime('%a'),daily.get(day,0)] for day in dates],'groupTitle':'Technician workload' if p.role in ('manager','supervisor') else 'IT team workload','groups':[[row[key] or 'Unassigned',row['resolved'],row['total']-row['resolved']] for row in grouping]}
    heat_dates=[today-timedelta(days=i) for i in range(27,-1,-1)]
    heat_counts=dict(q.filter(created__date__gte=heat_dates[0],created__date__lte=today).annotate(day=TruncDate('created')).values_list('day').annotate(n=Count('pk')))
    measured=q.filter(status__in=['resolved','closed'],resolved_at__isnull=False).values_list('created','resolved_at','sla_hours','priority')
    from .views import DEFAULT_SLA
    met=total_measured=0
    for created,resolved,hours,priority in measured.iterator():
        total_measured+=1
        met+=int(resolved-created<=timedelta(hours=hours or DEFAULT_SLA[priority]))
    chart_data['sla']=[met,total_measured]
    chart_data['heat']=[[day.isoformat(),heat_counts.get(day,0)] for day in heat_dates]
    active=q.exclude(status__in=['resolved','closed'])
    now=timezone.now()
    boundaries=[now-timedelta(hours=h) for h in (4,24,72,168)]
    age_stats=active.aggregate(
        a0=Count('pk',filter=Q(created__gt=boundaries[0])),
        a1=Count('pk',filter=Q(created__lte=boundaries[0],created__gt=boundaries[1])),
        a2=Count('pk',filter=Q(created__lte=boundaries[1],created__gt=boundaries[2])),
        a3=Count('pk',filter=Q(created__lte=boundaries[2],created__gt=boundaries[3])),
        a4=Count('pk',filter=Q(created__lte=boundaries[3])),
        assigned=Count('pk',filter=Q(assignee__isnull=False)),
        total=Count('pk'))
    aging=[[label,age_stats['a'+str(i)]] for i,label in enumerate(['Under 4h','4–24h','1–3 days','3–7 days','7+ days'])]
    active_count=age_stats['total']
    assigned=age_stats['assigned']
    from django.db import connection
    if connection.vendor=='postgresql':
        from django.db.models import Case, When, F, Value, DurationField, ExpressionWrapper
        from django.db.models.functions import Coalesce, NullIf
        fallback=Case(*[When(priority=k,then=Value(v)) for k,v in DEFAULT_SLA.items()],default=Value(24))
        duration=ExpressionWrapper(Coalesce(NullIf('sla_hours',Value(0)),fallback)*Value(timedelta(hours=1)),output_field=DurationField())
        overdue=active.annotate(deadline=ExpressionWrapper(F('created')+duration,output_field=Ticket._meta.get_field('created'))).filter(deadline__lt=now).count()
    else:
        # SQLite does not support integer times duration. Count using timestamp cutoffs.
        overdue=0
        for hours,priority in active.values_list('sla_hours','priority').distinct():
            cutoff=now-timedelta(hours=hours or DEFAULT_SLA[priority])
            overdue+=active.filter(sla_hours=hours,priority=priority,created__lt=cutoff).count()
    from django.db.models import Avg
    rating=q.filter(status__in=['resolved','closed'],rating__gte=1,rating__lte=5).aggregate(avg=Avg('rating'))['avg']
    ratio=lambda a,b:100*a/b if b else None
    chart_data['departments']=[[name,n] for name,n in q.values_list('department__name').annotate(n=Count('pk')).order_by('-n','department__name')]
    chart_data['aging']=aging
    chart_data['radar']=[['Resolved',ratio(stats['resolved'],stats['total'])],['Assigned',ratio(assigned,active_count)],['SLA met',ratio(met,total_measured)],['Not overdue',ratio(active_count-overdue,active_count)],['Feedback',float(rating)*20 if rating is not None else None]] if p.role in ('manager','supervisor','head','cio','admin') else None
    months=[]
    for i in range(5,-1,-1):
        ordinal=today.year*12+today.month-1-i
        months.append(today.replace(year=ordinal//12,month=ordinal%12+1,day=1))
    def month_counts(field,query):
        rows=query.filter(**{field+'__date__gte':months[0],field+'__date__lte':today}).annotate(month=TruncMonth(field)).values_list('month').annotate(n=Count('pk'))
        return {(month.year,month.month):n for month,n in rows}
    opened=month_counts('created',q)
    closed=month_counts('resolved_at',q.filter(status__in=['resolved','closed'],resolved_at__isnull=False))
    chart_data['monthly']=[[m.strftime('%b'),opened.get((m.year,m.month),0),closed.get((m.year,m.month),0)] for m in months]
    rating_counts=dict(q.filter(status__in=['resolved','closed'],rating__range=(1,5)).values_list('rating').annotate(n=Count('pk')))
    chart_data['ratings']=[[i,rating_counts.get(i,0)] for i in range(1,6)]
    from django.db.models.functions import Lower, Trim
    chart_data['recurring']=[[row['normalized'],row['n']] for row in q.annotate(normalized=Lower(Trim('title'))).values('normalized').annotate(n=Count('pk')).filter(n__gt=1).order_by('-n','normalized')[:10]]
    priority=request.GET.get('priority','')
    if priority in ('low','normal','high','critical'):q=q.filter(priority=priority)
    department=request.GET.get('department','')[:120]
    if department:q=q.filter(department__name=department)
    term=request.GET.get('q','')[:150];status=request.GET.get('status','')
    if term:
        import uuid
        match=Q(title__icontains=term)|Q(department__name__icontains=term)|Q(team__name__icontains=term)
        try:match|=Q(pk=uuid.UUID(term.upper().removeprefix('LGT-')))
        except ValueError:pass
        q=q.filter(match)
    if status in Ticket.Status.values:q=q.filter(status=status)
    page=Paginator(q.select_related('department','team','category','assignee').order_by('-created','pk'),25).get_page(request.GET.get('page'))
    params=request.GET.copy();params.pop('page',None)
    return render(request,'desk/workspace.html',{'profile':p,'page':page,'stats':stats,'team_stats':teams,'member_stats':members,'chart_data':chart_data,'selected_priority':priority,'specification_schema':field_schema(),'bulk_members':Profile.objects.filter(user__is_active=True,role__in=['agent','manager','supervisor']).filter(Q(team_id=p.team_id) if p.role in ('manager','supervisor') else Q()).select_related('user','team') if p.role in ('manager','supervisor','head','admin') else Profile.objects.none(),'priorities':['low','normal','high','critical'],'ticket_templates':list(TicketTemplate.objects.filter(active=True,team__active=True).filter(Q(category__isnull=True)|Q(category__active=True)).order_by('name').values('id','name','subject','description','team_id','category_id')[:100]),'brand':Branding.objects.filter(pk=1).first(),'teams':ITTeam.objects.filter(active=True),'categories':Category.objects.filter(active=True),'statuses':Ticket.Status.choices,'query':params.urlencode(),'term':term,'selected_status':status,'start':start,'end':end})
@never_cache
@login_required(login_url='/login/')
def ticket_page(request,pk):
    p=profile(request)
    if not p:return HttpResponseForbidden()
    t=get_object_or_404(scope(p).select_related('team','department','assignee'),pk=pk)
    manage=p.role in ('admin','head') or (p.role in ('agent','manager','supervisor') and p.team_id and p.team_id==t.team_id)
    replies=t.replies.select_related('author').order_by('created')
    if p.role=='employee':replies=replies.filter(internal=False)
    return render(request,'desk/ticket.html',{'profile':p,'t':t,'manage':manage,'milestones':milestones(t),'reopen_history':t.reopen_events.order_by('created'),'dependencies':t.dependencies.prefetch_related('followups').order_by('created') if p.role!='employee' else [],'pending_dependencies':t.dependencies.filter(completed_at__isnull=True).count(),'related':related_tickets(p,t)[:100],'reply_templates':list(ReplyTemplate.objects.filter(active=True,team=t.team).order_by('name').values('id','name','body')[:100]) if manage else [],'can_assign':manage and p.role in ('manager','supervisor','head','admin'),'replies':replies,'teams':ITTeam.objects.filter(active=True),'technicians':Profile.objects.filter(team=t.team,role__in=['agent','manager','supervisor'],user__is_active=True).select_related('user') if t.team_id else Profile.objects.none(),'statuses':[(v,label) for v,label in Ticket.Status.choices if allowed_status(t.status,v)],'brand':Branding.objects.filter(pk=1).first(),'attachments':t.attachments.defer('content').order_by('created'),'status_history':Audit.objects.filter(ticket=t).select_related('actor').order_by('created') if p.role!='employee' else Audit.objects.none(),'transfers':t.transfers.select_related('previous','current','actor').order_by('created') if p.role!='employee' else t.transfers.none(),'assignments':t.assignments.select_related('previous','current','actor').order_by('created') if p.role!='employee' else t.assignments.none()})


@never_cache
@login_required(login_url='/login/')
@require_http_methods(['GET','POST'])
def inbox(request):
    p=profile(request)
    if not p:return HttpResponseForbidden()
    q=Notification.objects.filter(recipient=request.user,ticket__in=scope(p))
    if request.method=='POST':
        if request.POST.get('preferences')=='1':
            p.email_notifications=request.POST.get('email')=='on'
            p.browser_notifications=request.POST.get('browser')=='on'
            p.save(update_fields=['email_notifications','browser_notifications'])
            return redirect('inbox')
        if request.POST.get('all')=='1':q.filter(read=False).update(read=True)
        else:
            nid=request.POST.get('id','')
            if not nid.isdigit():return HttpResponseForbidden()
            get_object_or_404(q,pk=nid)
            q.filter(pk=nid).update(read=True)
        return redirect('inbox')
    unread=q.filter(read=False).count()
    unread_only=request.GET.get('filter')=='unread'
    if unread_only:q=q.filter(read=False)
    return render(request,'desk/inbox.html',{'profile':p,'brand':Branding.objects.filter(pk=1).first(),'unread':unread,'unread_only':unread_only,'notifications':Paginator(q.select_related('ticket').order_by('-created','pk'),25).get_page(request.GET.get('page'))})
