from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils.dateparse import parse_date
from django.http import HttpResponseForbidden, HttpResponse
from django.core.cache import cache
from hashlib import sha256
from django.conf import settings
from .models import Ticket, ITTeam, Category, Profile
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
    term=request.GET.get('q','')[:150];status=request.GET.get('status','')
    if term:q=q.filter(Q(title__icontains=term)|Q(department__name__icontains=term))
    if status in Ticket.Status.values:q=q.filter(status=status)
    page=Paginator(q.select_related('department','team','category','assignee').order_by('-created','pk'),25).get_page(request.GET.get('page'))
    params=request.GET.copy();params.pop('page',None)
    return render(request,'desk/workspace.html',{'profile':p,'page':page,'stats':stats,'team_stats':teams,'brand':Branding.objects.filter(pk=1).first(),'teams':ITTeam.objects.filter(active=True),'categories':Category.objects.filter(active=True),'statuses':Ticket.Status.choices,'query':params.urlencode(),'term':term,'selected_status':status,'start':start,'end':end})
@never_cache
@login_required(login_url='/login/')
def ticket_page(request,pk):
    p=profile(request)
    if not p:return HttpResponseForbidden()
    t=get_object_or_404(scope(p).select_related('team','department','assignee'),pk=pk)
    manage=p.role=='admin' or (p.role in ('agent','manager') and p.team_id and p.team_id==t.team_id)
    replies=t.replies.select_related('author').order_by('created')
    if p.role=='employee':replies=replies.filter(internal=False)
    return render(request,'desk/ticket.html',{'profile':p,'t':t,'manage':manage,'can_assign':manage and p.role in ('manager','admin'),'replies':replies,'teams':ITTeam.objects.filter(active=True),'technicians':Profile.objects.filter(team=t.team,role__in=['agent','manager'],user__is_active=True).select_related('user') if t.team_id else Profile.objects.none(),'statuses':Ticket.Status.choices,'brand':Branding.objects.filter(pk=1).first(),'attachments':t.attachments.defer('content').order_by('created')})

