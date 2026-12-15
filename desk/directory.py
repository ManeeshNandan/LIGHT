import csv
import io
import re
from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from .models import Profile, Department, ITTeam, Branding
from .views import profile, payload
User=get_user_model()
def authorized(request):
    p=profile(request)
    return bool(p and p.role=='admin')
def error(message,status=400):
    return JsonResponse({'error':message},status=status)
@require_http_methods(['GET','POST'])
def employees(request):
    if not authorized(request):return error('Forbidden',403)
    if request.method=='POST':
        d=payload(request)
        try:
            with transaction.atomic():create_employee(d)
        except ValueError as e:return error(str(e))
        return JsonResponse({'created':True},status=201)
    return JsonResponse({'employees':list(Profile.objects.order_by('user__username').values('user__username','user__first_name','user__last_name','user__is_active','department__name','team__name','role')[:2000])})
def create_employee(d):
    eid=d.get('employee_id','')
    name=d.get('name','')
    department=d.get('department','')
    team=d.get('team','')
    role=d.get('role','employee')
    if not all(isinstance(v,str) for v in (eid,name,department,team,role)):raise ValueError('Invalid employee fields')
    eid=eid.strip();name=name.strip();department=department.strip();team=team.strip()
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,40}',eid) or not name or len(name)>150 or not department or len(department)>120:raise ValueError('Invalid employee ID, name or department')
    if role not in ('employee','agent','manager','supervisor'):raise ValueError('Only employee, agent, supervisor and manager provisioning supported')
    if User.objects.filter(username=eid).exists():raise ValueError('Employee ID already exists: '+eid)
    target=ITTeam.objects.filter(name=team,active=True).first() if team else None
    if role in ('agent','manager','supervisor') and not target:raise ValueError('Active IT team required')
    if role=='employee' and team:raise ValueError('Employee must not have IT team')
    dept,_=Department.objects.get_or_create(name=department)
    u=User.objects.create_user(username=eid,first_name=name,is_active=False)
    Profile.objects.create(user=u,department=dept,team=target,role=role)
@require_http_methods(['POST'])
def import_employees(request):
    if not authorized(request):return error('Forbidden',403)
    f=request.FILES.get('file')
    if not f or not 0<f.size<=1024*1024:return error('CSV file up to 1 MiB required')
    try:
        reader=csv.DictReader(io.StringIO(f.read().decode('utf-8-sig'),newline=''))
        expected={'employee_id','name','department','team','role'}
        if not reader.fieldnames or set(reader.fieldnames)!=expected or len(reader.fieldnames)!=5:raise ValueError('Required columns: employee_id,name,department,team,role')
        count=0
        with transaction.atomic():
            for row in reader:
                count+=1
                if count>1000:raise ValueError('Maximum 1000 rows')
                if None in row or any(v is None for v in row.values()):raise ValueError('Malformed row '+str(count+1))
                create_employee(row)
            if not count:raise ValueError('Empty CSV')
    except (UnicodeError,csv.Error,ValueError) as e:return error(str(e))
    return JsonResponse({'created':count},status=201)
@require_http_methods(['GET','POST'])
def team_directory(request):
    if not authorized(request):return error('Forbidden',403)
    if request.method=='POST':
        name=payload(request).get('name')
        if not isinstance(name,str) or not name.strip() or len(name.strip())>120:return error('Invalid team name')
        _,created=ITTeam.objects.get_or_create(name=name.strip())
        if not created:return error('Team already exists')
    return JsonResponse({'teams':list(ITTeam.objects.order_by('name').values('id','name','active'))})
@require_http_methods(['GET','POST'])
def branding(request):
    if request.method=='POST' and not authorized(request):return error('Forbidden',403)
    obj,_=Branding.objects.get_or_create(pk=1)
    if request.method=='POST':
        d=request.POST if request.content_type.startswith('multipart/') else payload(request)
        name=d.get('company_name')
        colors=[d.get(k) for k in ('primary','secondary','accent')]
        if not isinstance(name,str) or not name.strip() or len(name)>80 or any(not isinstance(c,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',c) for c in colors):return error('Invalid branding')
        f=request.FILES.get('logo')
        if f:
            if not 0<f.size<=262144:return error('PNG logo up to 256 KiB required')
            content=f.read()
            if not content.startswith(b'\x89PNG\r\n\x1a\n'):return error('PNG logo required')
            obj.logo=content
        obj.company_name=name.strip()
        obj.primary,obj.secondary,obj.accent=colors
        obj.save()
    return JsonResponse({'company_name':obj.company_name,'primary':obj.primary,'secondary':obj.secondary,'accent':obj.accent,'logo':bool(obj.logo)})
@require_http_methods(['GET'])
def logo(request):
    obj=Branding.objects.filter(pk=1).first()
    if not obj or not obj.logo:return HttpResponse(status=404)
    response=HttpResponse(bytes(obj.logo),content_type='image/png')
    response['X-Content-Type-Options']='nosniff'
    return response

@require_http_methods(['POST'])
@transaction.atomic
def edit_employee(request,eid):
    if not authorized(request):return error('Forbidden',403)
    p=Profile.objects.select_for_update().select_related('user').filter(user__username=eid).first()
    if not p:return error('Not found',404)
    if p.user.is_superuser or p.role in ('admin','cio','head'):return error('Privileged accounts require Django administration',403)
    d=payload(request)
    if set(d)-{'name','active'}:return error('Unsupported field')
    if 'name' in d and (not isinstance(d['name'],str) or not d['name'].strip() or len(d['name'].strip())>150):return error('Invalid name')
    if 'active' in d and type(d['active']) is not bool:return error('Invalid activation flag')
    if d.get('active') and not p.user.has_usable_password():return error('Set a password through Django administration first')
    if 'name' in d:p.user.first_name=d['name'].strip()
    if 'active' in d:p.user.is_active=d['active']
    p.user.save(update_fields=['first_name','is_active'])
    return JsonResponse({'active':p.user.is_active,'name':p.user.first_name})
