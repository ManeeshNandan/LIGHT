import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q
from .models import Ticket,Profile,Reply,Audit,Department
def profile(request):
    if not request.user.is_authenticated or not request.user.is_active: return None
    return Profile.objects.filter(user=request.user).first()
def scope(p):
    q=Ticket.objects.all()
    return q if p.role == 'admin' else q.filter(Q(department=p.department)|Q(destination=p.department))
def payload(request):
    try:
        d=json.loads(request.body)
        return d if isinstance(d,dict) else {}
    except (ValueError,UnicodeError): return {}
def record(t):
    return {'id':str(t.id),'title':t.title,'description':t.description,'status':t.status,'priority':t.priority,'department':t.department.name,'destination':t.destination.name if t.destination_id else None}
@require_http_methods(['GET','POST'])
def tickets(request):
    p=profile(request)
    if not p:return JsonResponse({'error':'Authentication required'},status=403)
    if request.method=='GET':
        return JsonResponse({'tickets':[record(t) for t in scope(p).select_related('department').order_by('-created')[:200]]})
    d=payload(request)
    title=d.get('title'); body=d.get('description'); priority=d.get('priority','normal')
    if not isinstance(title,str) or not title.strip() or len(title)>150 or not isinstance(body,str) or not body.strip() or len(body)>10000 or priority not in ['low','normal','high','critical']:
        return JsonResponse({'error':'Invalid ticket'},status=400)
    dest=d.get('destination')
    if not isinstance(dest,int) or isinstance(dest,bool):return JsonResponse({'error':'Destination required'},status=400)
    target=Department.objects.filter(pk=dest).first()
    if not target:return JsonResponse({'error':'Invalid destination'},status=400)
    t=Ticket.objects.create(title=title.strip(),description=body,priority=priority,department=p.department,destination=target,creator=request.user)
    return JsonResponse(record(t),status=201)
@require_http_methods(['GET','POST'])
@transaction.atomic
def detail(request,pk):
    p=profile(request)
    if not p:return JsonResponse({'error':'Authentication required'},status=403)
    t=scope(p).select_for_update().filter(pk=pk).first()
    if not t:return JsonResponse({'error':'Not found'},status=404)
    if request.method=='POST':
        d=payload(request); body=d.get('reply',''); status=d.get('status',t.status)
        if not isinstance(body,str) or len(body)>10000 or status not in Ticket.Status.values:
            return JsonResponse({'error':'Invalid update'},status=400)
        if status!=t.status and not (p.role=='admin' or (p.role=='agent' and t.destination_id==p.department_id)):return JsonResponse({'error':'Forbidden'},status=403)
        if status!=t.status:
            Audit.objects.create(ticket=t,actor=request.user,previous=t.status,current=status)
            t.status=status;t.save(update_fields=['status'])
        if body.strip():Reply.objects.create(ticket=t,author=request.user,body=body)
    return JsonResponse({**record(t),'replies':list(t.replies.order_by('created').values('author__username','body','created'))})
