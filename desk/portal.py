from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from datetime import timedelta
from django.utils.dateparse import parse_date
from django.http import HttpResponseForbidden, HttpResponse
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
from hashlib import sha256
from django.conf import settings
from .models import Ticket, ITTeam, Category, Profile, Notification, Audit
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from .models import Branding
from .views import profile, scope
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
    teams=list(q.values('team__name').annotate(total=Count('pk'),resolved=Count('pk',filter=Q(status__in=['resolved','closed']))).order_by('team__name')) if p.role in ('manager','cio','admin') else []
    members=list(q.values('assignee__username').annotate(total=Count('pk'),resolved=Count('pk',filter=Q(status__in=['resolved','closed']))).order_by('assignee__username')) if p.role in ('manager','cio','admin') else []
    status_counts=dict(q.values_list('status').annotate(n=Count('pk')))
    priority_counts=dict(q.values_list('priority').annotate(n=Count('pk')))
    today=timezone.localdate()
    dates=[today-timedelta(days=i) for i in range(6,-1,-1)]
    daily=dict(q.filter(created__date__gte=dates[0],created__date__lte=today).annotate(day=TruncDate('created')).values_list('day').annotate(n=Count('pk')))
    grouping=members if p.role=='manager' else list(q.values('team__name').annotate(total=Count('pk'),resolved=Count('pk',filter=Q(status__in=['resolved','closed']))).order_by('team__name'))
    key='assignee__username' if p.role=='manager' else 'team__name'
    chart_data={'status':[[label,status_counts.get(value,0)] for value,label in Ticket.Status.choices],'priority':[[value.title(),priority_counts.get(value,0)] for value in ('low','normal','high','critical')],'trend':[[day.strftime('%a'),daily.get(day,0)] for day in dates],'groupTitle':'Technician workload' if p.role=='manager' else 'IT team workload','groups':[[row[key] or 'Unassigned',row['resolved'],row['total']-row['resolved']] for row in grouping]}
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
    term=request.GET.get('q','')[:150];status=request.GET.get('status','')
    if term:q=q.filter(Q(title__icontains=term)|Q(department__name__icontains=term))
    if status in Ticket.Status.values:q=q.filter(status=status)
    page=Paginator(q.select_related('department','team','category','assignee').order_by('-created','pk'),25).get_page(request.GET.get('page'))
    params=request.GET.copy();params.pop('page',None)
    return render(request,'desk/workspace.html',{'profile':p,'page':page,'stats':stats,'team_stats':teams,'member_stats':members,'chart_data':chart_data,'brand':Branding.objects.filter(pk=1).first(),'teams':ITTeam.objects.filter(active=True),'categories':Category.objects.filter(active=True),'statuses':Ticket.Status.choices,'query':params.urlencode(),'term':term,'selected_status':status,'start':start,'end':end})
@never_cache
@login_required(login_url='/login/')
def ticket_page(request,pk):
    p=profile(request)
    if not p:return HttpResponseForbidden()
    t=get_object_or_404(scope(p).select_related('team','department','assignee'),pk=pk)
    manage=p.role=='admin' or (p.role in ('agent','manager') and p.team_id and p.team_id==t.team_id)
    replies=t.replies.select_related('author').order_by('created')
    if p.role=='employee':replies=replies.filter(internal=False)
    return render(request,'desk/ticket.html',{'profile':p,'t':t,'manage':manage,'can_assign':manage and p.role in ('manager','admin'),'replies':replies,'teams':ITTeam.objects.filter(active=True),'technicians':Profile.objects.filter(team=t.team,role__in=['agent','manager'],user__is_active=True).select_related('user') if t.team_id else Profile.objects.none(),'statuses':Ticket.Status.choices,'brand':Branding.objects.filter(pk=1).first(),'attachments':t.attachments.defer('content').order_by('created'),'status_history':Audit.objects.filter(ticket=t).select_related('actor').order_by('created') if p.role!='employee' else Audit.objects.none(),'transfers':t.transfers.select_related('previous','current','actor').order_by('created') if p.role!='employee' else t.transfers.none(),'assignments':t.assignments.select_related('previous','current','actor').order_by('created') if p.role!='employee' else t.assignments.none()})


@never_cache
@login_required(login_url='/login/')
@require_http_methods(['GET','POST'])
def inbox(request):
    p=profile(request)
    if not p:return HttpResponseForbidden()
    q=Notification.objects.filter(recipient=request.user,ticket__in=scope(p))
    if request.method=='POST':
        if request.POST.get('all')=='1':q.filter(read=False).update(read=True)
        else:
            nid=request.POST.get('id','')
            if not nid.isdigit():return HttpResponseForbidden()
            get_object_or_404(q,pk=nid)
            q.filter(pk=nid).update(read=True)
        return redirect('inbox')
    return render(request,'desk/inbox.html',{'profile':p,'brand':Branding.objects.filter(pk=1).first(),'unread':q.filter(read=False).count(),'notifications':Paginator(q.select_related('ticket').order_by('-created','pk'),25).get_page(request.GET.get('page'))})
