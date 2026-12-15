from datetime import timedelta
from django.db.models import Count,Q,Sum
from django.db.models.functions import Lower,Trim
from django.db.models.fields.json import KeyTextTransform
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.utils.dateparse import parse_date
from .models import Branding,Ticket
from .views import profile,scope,DEFAULT_SLA

LEADERS=('manager','supervisor','head','cio','admin')
DIMENSIONS={'team':('team_id','team__name'),'department':('department_id','department__name'),'technician':('assignee_id','assignee__username')}

def breakdown(q,dimension):
    key,label=DIMENSIONS[dimension]
    return [{'key':str(row[key]) if row[key] is not None else 'none','label':row[label] or 'Unassigned','count':row['count'],'hold':row['hold'],'critical':row['critical']} for row in q.values(key,label).annotate(count=Count('pk'),hold=Count('pk',filter=Q(status='hold')),critical=Count('pk',filter=Q(priority='critical'))).order_by('-count',label)]

def recurring_values(q,key):
    expr=Lower(Trim(KeyTextTransform('value',KeyTextTransform(key,'specifications'))))
    return list(q.annotate(normalized=expr).exclude(normalized__isnull=True).exclude(normalized='').values('normalized').annotate(count=Count('pk')).filter(count__gt=1).order_by('-count','normalized')[:15])

@never_cache
@require_GET
def management_analytics(request):
    p=profile(request)
    if not p or p.role not in LEADERS:return HttpResponseForbidden()
    q=scope(p)
    active=q.exclude(status__in=['resolved','closed'])
    now=timezone.now()
    summary=active.aggregate(total=Count('pk'),unassigned=Count('pk',filter=Q(assignee__isnull=True)),hold=Count('pk',filter=Q(status='hold')),critical=Count('pk',filter=Q(priority='critical')),escalated=Count('pk',filter=Q(escalated_at__isnull=False)))
    # Calculate deadline breaches portably without loading entire tickets into memory.
    summary['overdue']=sum(1 for created,hours,priority in active.values_list('created','sla_hours','priority').iterator(chunk_size=2000) if created+timedelta(hours=hours or DEFAULT_SLA[priority])<now)
    pending_dependency_tickets=active.filter(dependencies__completed_at__isnull=True,dependencies__isnull=False).distinct().count()
    groups=[{'name':name,'rows':breakdown(active,dimension),'dimension':dimension} for name,dimension in [('IT team','team'),('Requesting department','department'),('Assigned technician','technician')]]
    dimension=request.GET.get('dimension','')
    key=request.GET.get('key','')
    selected=active
    if dimension in DIMENSIONS and key:
        field=DIMENSIONS[dimension][0]
        if key=='none':selected=selected.filter(**{field+'__isnull':True})
        elif key.isdigit() and len(key)<=18:selected=selected.filter(**{field:int(key)})
        else:selected=selected.none()
    status=request.GET.get('status','')
    if status in ('open','assigned','progress','waiting','hold'):selected=selected.filter(status=status)
    page=Paginator(selected.select_related('team','department','assignee').order_by('-created','pk'),25).get_page(request.GET.get('page'))
    params=request.GET.copy();params.pop('page',None)
    # Historical complaint cohort is independent of the live backlog.
    try:days=int(request.GET.get('days','30'))
    except ValueError:days=30
    if days not in (30,90,365):days=30
    cohort=q.filter(origin='request',created__gte=now-timedelta(days=days))
    categories=list(cohort.values('category__name').annotate(count=Count('pk')).order_by('-count','category__name')[:15])
    recurring=list(cohort.annotate(normalized=Lower(Trim('title'))).values('normalized').annotate(count=Count('pk')).filter(count__gt=1).order_by('-count','normalized')[:15])
    models=recurring_values(cohort,'model_number')
    assets=recurring_values(cohort,'asset_id')
    applications=recurring_values(cohort,'application')
    return render(request,'desk/analytics.html',{'profile':p,'brand':Branding.objects.filter(pk=1).first(),'summary':summary,'dependency_count':pending_dependency_tickets,'groups':groups,'page':page,'query':params.urlencode(),'days':days,'categories':categories,'recurring':recurring,'models':models,'assets':assets,'applications':applications,'dimension':dimension,'key':key,'status':status})
