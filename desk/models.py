import uuid
from django.conf import settings
from django.db import models
class Department(models.Model):
    name=models.CharField(max_length=120,unique=True)
    def __str__(self): return self.name
class Profile(models.Model):
    user=models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    department=models.ForeignKey(Department,on_delete=models.PROTECT)
    role=models.CharField(max_length=12,choices=[('employee','Employee'),('agent','IT Agent'),('admin','IT Admin')],default='employee')
class Ticket(models.Model):
    class Status(models.TextChoices):
        OPEN='open','Open'
        ASSIGNED='assigned','Assigned'
        PROGRESS='progress','In progress'
        WAITING='waiting','Waiting'
        RESOLVED='resolved','Resolved'
        CLOSED='closed','Closed'
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    title=models.CharField(max_length=150)
    description=models.TextField()
    department=models.ForeignKey(Department,on_delete=models.PROTECT)
    destination=models.ForeignKey(Department,on_delete=models.PROTECT,related_name='incoming_tickets',null=True,blank=True)
    creator=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    status=models.CharField(max_length=12,choices=Status.choices,default=Status.OPEN)
    priority=models.CharField(max_length=12,choices=[(x,x.title()) for x in ['low','normal','high','critical']],default='normal')
    created=models.DateTimeField(auto_now_add=True)
class Reply(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.CASCADE,related_name='replies')
    author=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    body=models.TextField()
    created=models.DateTimeField(auto_now_add=True)
class Audit(models.Model):
    ticket=models.ForeignKey(Ticket,on_delete=models.PROTECT)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    previous=models.CharField(max_length=12)
    current=models.CharField(max_length=12)
    created=models.DateTimeField(auto_now_add=True)
