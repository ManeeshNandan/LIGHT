from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from .models import TicketDependency,DependencyFollowup
from .views import profile,scope,payload,notify

@require_http_methods(['POST'])
@transaction.atomic
def dependency_action(request,pk):
    p=profile(request)
    if not p or p.role not in ('agent','supervisor','manager','head','admin'):return JsonResponse({'error':'Forbidden'},status=403)
    t=scope(p).select_for_update().filter(pk=pk).first()
    if not t:return JsonResponse({'error':'Ticket unavailable'},status=404)
    if t.status in ('resolved','closed'):return JsonResponse({'error':'Ticket is completed'},status=400)
    d=payload(request)
    action=d.get('action')
    notes=d.get('notes','')
    if not isinstance(notes,str) or not notes.strip() or len(notes)>2000:return JsonResponse({'error':'Notes required (maximum 2000 characters)'},status=400)
    if action=='add':
        kind=d.get('kind'); responsible=d.get('responsible'); raw=d.get('due_at')
        if not isinstance(kind,str) or kind not in dict(TicketDependency.TYPES) or not isinstance(responsible,str) or not responsible.strip() or len(responsible)>150 or not isinstance(raw,str) or len(raw)>50:return JsonResponse({'error':'Invalid dependency fields'},status=400)
        try:due=parse_datetime(raw)
        except (ValueError,OverflowError):due=None
        if not due or timezone.is_naive(due) or due<=timezone.now():return JsonResponse({'error':'Future deadline with timezone required'},status=400)
        if t.dependencies.filter(completed_at__isnull=True).count()>=25:return JsonResponse({'error':'Maximum 25 pending dependencies'},status=400)
        item=TicketDependency.objects.create(ticket=t,kind=kind,responsible=responsible.strip(),reason=notes.strip(),due_at=due,created_by=request.user)
    elif action in ('followup','complete'):
        uid=d.get('id')
        if type(uid) is not int:return JsonResponse({'error':'Invalid dependency'},status=400)
        item=t.dependencies.filter(pk=uid,completed_at__isnull=True).first()
        if not item:return JsonResponse({'error':'Pending dependency unavailable'},status=404)
        if action=='complete':
            item.completed_at=timezone.now();item.completed_by=request.user;item.completion_notes=notes.strip();item.save(update_fields=['completed_at','completed_by','completion_notes'])
        else:DependencyFollowup.objects.create(dependency=item,actor=request.user,notes=notes.strip())
    else:return JsonResponse({'error':'Invalid action'},status=400)
    t.revision+=1;t.save(update_fields=['revision'])
    notify(t,request.user,'Dependency '+{'add':'added','followup':'follow-up recorded','complete':'completed'}[action],internal=True)
    return JsonResponse({'id':item.pk,'revision':t.revision})
