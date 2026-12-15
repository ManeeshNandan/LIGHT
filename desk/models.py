import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
class Department(models.Model):
    name=models.CharField(max_length=120,unique=True)
    def __str__(self): return self.name
class ITTeam(models.Model):
    name=models.CharField(max_length=120,unique=True)
    active=models.BooleanField(default=True)
    def __str__(self): return self.name
class Profile(models.Model):
    user=models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    department=models.ForeignKey(Department,on_delete=models.PROTECT)
    team=models.ForeignKey(ITTeam,on_delete=models.PROTECT,null=True,blank=True)
    email_notifications=models.BooleanField(default=True)
    browser_notifications=models.BooleanField(default=False)
    role=models.CharField(max_length=12,choices=[('employee','Employee'),('agent','IT Agent'),('manager','IT Manager'),('supervisor','IT Supervisor'),('head','IT Head'),('cio','CIO'),('admin','IT Admin')],default='employee')
class SLAPolicy(models.Model):
    priority=models.CharField(max_length=12,unique=True,choices=[(p,p.title()) for p in ('low','normal','high','critical')])
    hours=models.PositiveIntegerField(validators=[MinValueValidator(1),MaxValueValidator(8760)])
    def __str__(self): return self.priority
class Category(models.Model):
    name=models.CharField(max_length=120,unique=True)
    active=models.BooleanField(default=True)
    def __str__(self):return self.name
class Ticket(models.Model):
    class Status(models.TextChoices):
        OPEN='open','Open'
        ASSIGNED='assigned','Assigned'
        PROGRESS='progress','In progress'
        WAITING='waiting','Waiting'
        HOLD='hold','On hold'
        RESOLVED='resolved','Resolved'
        CLOSED='closed','Closed'
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    category=models.ForeignKey(Category,on_delete=models.PROTECT,null=True,blank=True)
    title=models.CharField(max_length=150)
    description=models.TextField()
    department=models.ForeignKey(Department,on_delete=models.PROTECT)
    team=models.ForeignKey(ITTeam,on_delete=models.PROTECT,null=True,blank=True,related_name='tickets')
    assignee=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name='assigned_tickets')
    creator=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    status=models.CharField(max_length=12,choices=Status.choices,default=Status.OPEN)
    priority=models.CharField(max_length=12,choices=[(x,x.title()) for x in ['low','normal','high','critical']],default='normal')
    created=models.DateTimeField(auto_now_add=True)
    first_response_at=models.DateTimeField(null=True,blank=True)
    escalated_at=models.DateTimeField(null=True,blank=True)
    resolved_at=models.DateTimeField(null=True,blank=True)
    sla_hours=models.PositiveIntegerField(null=True,blank=True)
    rating=models.PositiveSmallIntegerField(null=True,blank=True,choices=[(n,str(n)) for n in range(1,6)])
    resolution_reason=models.TextField(blank=True)
    revision=models.PositiveBigIntegerField(default=0)
    acknowledged_at=models.DateTimeField(null=True,blank=True)
    attended_at=models.DateTimeField(null=True,blank=True)
    attendance_policy=models.JSONField(default=dict,blank=True)
    origin=models.CharField(max_length=16,choices=[('request','Employee request'),('self','IT self-reported'),('monitoring','Proactive monitoring'),('preventive','Preventive work')],default='request')
    reopen_count=models.PositiveIntegerField(default=0)
    specifications=models.JSONField(default=dict,blank=True)
    @property
    def reference(self):return 'LGT-'+self.id.hex.upper()
    class Meta:
        indexes=[models.Index(fields=['team','status','created'],name='desk_ticket_team_status_idx'),models.Index(fields=['department','created'],name='desk_ticket_dept_created_idx'),models.Index(fields=['status','created'],name='desk_ticket_status_created_idx')]
class Transfer(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.PROTECT,related_name='transfers')
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    previous=models.ForeignKey(ITTeam,on_delete=models.PROTECT,null=True,related_name='+')
    current=models.ForeignKey(ITTeam,on_delete=models.PROTECT,related_name='+')
    created=models.DateTimeField(auto_now_add=True)
class Reply(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.CASCADE,related_name='replies')
    author=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    body=models.TextField()
    internal=models.BooleanField(default=False)
    created=models.DateTimeField(auto_now_add=True)
class Audit(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.PROTECT)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    previous=models.CharField(max_length=12)
    current=models.CharField(max_length=12)
    created=models.DateTimeField(auto_now_add=True)

class Assignment(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.PROTECT,related_name='assignments')
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='+')
    previous=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,related_name='+')
    current=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,related_name='+')
    created=models.DateTimeField(auto_now_add=True)

class Notification(models.Model):
    recipient=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='desk_notifications')
    ticket=models.ForeignKey(Ticket,on_delete=models.CASCADE)
    message=models.CharField(max_length=180)
    created=models.DateTimeField(auto_now_add=True)
    read=models.BooleanField(default=False)

class Attachment(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    ticket=models.ForeignKey(Ticket,on_delete=models.CASCADE,related_name='attachments')
    uploader=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    name=models.CharField(max_length=180)
    content=models.BinaryField(editable=False)
    size=models.PositiveIntegerField()
    created=models.DateTimeField(auto_now_add=True)

class Branding(models.Model):
    id=models.PositiveSmallIntegerField(primary_key=True,default=1,editable=False)
    company_name=models.CharField(max_length=80,default='LIGHT')
    primary=models.CharField(max_length=7,default='#6366F1')
    secondary=models.CharField(max_length=7,default='#111827')
    accent=models.CharField(max_length=7,default='#2DD4BF')
    logo=models.BinaryField(null=True,blank=True,editable=False)
    def __str__(self):return self.company_name

class EmailOutbox(models.Model):
    notification=models.OneToOneField(Notification,on_delete=models.CASCADE)
    state=models.CharField(max_length=12,default='queued',choices=[(s,s) for s in ('queued','sent','failed','cancelled')])
    attempts=models.PositiveSmallIntegerField(default=0)
    next_attempt=models.DateTimeField(default=timezone.now)
    sent_at=models.DateTimeField(null=True,blank=True)
    last_error=models.CharField(max_length=120,blank=True)
    class Meta:
        indexes=[models.Index(fields=['state','next_attempt'],name='desk_email_state_attempt_idx')]

class TicketTemplate(models.Model):
    name=models.CharField(max_length=120,unique=True)
    subject=models.CharField(max_length=150)
    description=models.TextField()
    team=models.ForeignKey(ITTeam,on_delete=models.PROTECT)
    category=models.ForeignKey(Category,on_delete=models.PROTECT,null=True,blank=True)
    active=models.BooleanField(default=True)
    def __str__(self):return self.name

class ReplyTemplate(models.Model):
    name=models.CharField(max_length=120)
    body=models.TextField()
    team=models.ForeignKey(ITTeam,on_delete=models.PROTECT)
    active=models.BooleanField(default=True)
    def __str__(self):return self.name

class TicketLink(models.Model):
    left=models.ForeignKey(Ticket,on_delete=models.PROTECT,related_name='links_left')
    right=models.ForeignKey(Ticket,on_delete=models.PROTECT,related_name='links_right')
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['left','right'],name='desk_unique_ticket_link'),models.CheckConstraint(condition=models.Q(left__lt=models.F('right')),name='desk_ordered_ticket_link')]

class StatusRestriction(models.Model):
    previous=models.CharField(max_length=12,choices=Ticket.Status.choices)
    current=models.CharField(max_length=12,choices=Ticket.Status.choices)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['previous','current'],name='desk_unique_status_restriction')]
    def __str__(self):return self.previous+' → '+self.current

class TeamSLAPolicy(models.Model):
    team=models.ForeignKey(ITTeam,on_delete=models.PROTECT)
    priority=models.CharField(max_length=12,choices=Ticket._meta.get_field('priority').choices)
    acknowledgement_minutes=models.PositiveIntegerField(default=15,validators=[MinValueValidator(1),MaxValueValidator(10080)])
    attendance_minutes=models.PositiveIntegerField(default=30,validators=[MinValueValidator(1),MaxValueValidator(10080)])
    resolution_hours=models.PositiveIntegerField(default=24,validators=[MinValueValidator(1),MaxValueValidator(8760)])
    manager_delay_minutes=models.PositiveIntegerField(default=15,validators=[MaxValueValidator(10080)])
    head_delay_minutes=models.PositiveIntegerField(default=30,validators=[MaxValueValidator(10080)])
    cio_delay_minutes=models.PositiveIntegerField(default=60,validators=[MaxValueValidator(10080)])
    class Meta:
        constraints=[models.UniqueConstraint(fields=['team','priority'],name='desk_team_priority_sla')]
    def clean(self):
        from django.core.exceptions import ValidationError
        if not self.acknowledgement_minutes<=self.attendance_minutes<=self.resolution_hours*60:
            raise ValidationError('Acknowledgement <= attendance <= resolution is required.')
        if not self.manager_delay_minutes<=self.head_delay_minutes<=self.cio_delay_minutes:
            raise ValidationError('Escalation delays must be ordered.')
    def __str__(self):return str(self.team)+' / '+self.priority

class SLAEscalation(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.PROTECT,related_name='sla_events')
    milestone=models.CharField(max_length=16)
    level=models.CharField(max_length=12)
    created=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['ticket','milestone','level'],name='desk_sla_event_unique')]

class TicketDependency(models.Model):
    TYPES=[('vendor','External vendor'),('team','Internal IT team'),('parts','Spare parts'),('approval','Approval'),('user','User availability'),('other','Other')]
    ticket=models.ForeignKey(Ticket,on_delete=models.PROTECT,related_name='dependencies')
    kind=models.CharField(max_length=12,choices=TYPES)
    responsible=models.CharField(max_length=150)
    reason=models.TextField()
    due_at=models.DateTimeField()
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='+')
    created=models.DateTimeField(auto_now_add=True)
    completed_at=models.DateTimeField(null=True,blank=True)
    completed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='+')
    completion_notes=models.TextField(blank=True)
    reminded_at=models.DateTimeField(null=True,blank=True)
    class Meta:
        indexes=[models.Index(fields=['completed_at','due_at'],name='desk_dep_due_idx')]

class DependencyFollowup(models.Model):
    dependency=models.ForeignKey(TicketDependency,on_delete=models.PROTECT,related_name='followups')
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    notes=models.TextField()
    created=models.DateTimeField(auto_now_add=True)

class ReopenEvent(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.PROTECT,related_name='reopen_events')
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    previous_status=models.CharField(max_length=12)
    reason=models.TextField()
    previous_resolution=models.TextField(blank=True)
    previous_resolved_at=models.DateTimeField(null=True,blank=True)
    created=models.DateTimeField(auto_now_add=True)

class CategoryField(models.Model):
    category=models.ForeignKey(Category,on_delete=models.PROTECT,related_name='specification_fields')
    key=models.SlugField(max_length=60)
    label=models.CharField(max_length=120)
    field_type=models.CharField(max_length=12,choices=[('text','Text'),('number','Non-negative integer'),('choice','Choice')],default='text')
    options=models.JSONField(default=list,blank=True)
    required=models.BooleanField(default=False)
    active=models.BooleanField(default=True)
    position=models.PositiveSmallIntegerField(default=0)
    class Meta:
        ordering=['position','pk']
        constraints=[models.UniqueConstraint(fields=['category','key'],name='desk_category_field_key')]
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.field_type=='choice':
            if not isinstance(self.options,list) or not 1<=len(self.options)<=50 or not all(isinstance(x,str) and x.strip() and len(x)<=120 for x in self.options) or len(set(self.options))!=len(self.options):
                raise ValidationError({'options':'Use a JSON list of 1–50 unique nonempty strings, each up to 120 characters.'})
        elif self.options:
            raise ValidationError({'options':'Only choice fields have options.'})
    def __str__(self):return str(self.category)+' / '+self.label
