import uuid
from django.conf import settings
from django.db import migrations, models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator

class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='Department',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("name", models.CharField(max_length=120,unique=True)),
        ]),
        migrations.CreateModel(name='ITTeam',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("name", models.CharField(max_length=120,unique=True)),
            ("active", models.BooleanField(default=True)),
        ]),
        migrations.CreateModel(name='Profile',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("user", models.OneToOneField(to=settings.AUTH_USER_MODEL,on_delete=models.CASCADE)),
            ("department", models.ForeignKey(to="desk.department",on_delete=models.PROTECT)),
            ("team", models.ForeignKey(to="desk.itteam",on_delete=models.PROTECT,null=True,blank=True)),
            ("role", models.CharField(max_length=12,choices=[('employee','Employee'),('agent','IT Agent'),('manager','IT Manager'),('cio','CIO'),('admin','IT Admin')],default='employee')),
        ]),
        migrations.CreateModel(name='SLAPolicy',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("priority", models.CharField(max_length=12,unique=True,choices=[(p,p.title()) for p in ('low','normal','high','critical')])),
            ("hours", models.PositiveIntegerField(validators=[MinValueValidator(1),MaxValueValidator(8760)])),
        ]),
        migrations.CreateModel(name='Category',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("name", models.CharField(max_length=120,unique=True)),
            ("active", models.BooleanField(default=True)),
        ]),
        migrations.CreateModel(name='Ticket',fields=[
            ("id", models.UUIDField(primary_key=True,serialize=False,default=uuid.uuid4,editable=False)),
            ("category", models.ForeignKey(to="desk.category",on_delete=models.PROTECT,null=True,blank=True)),
            ("title", models.CharField(max_length=150)),
            ("description", models.TextField()),
            ("department", models.ForeignKey(to="desk.department",on_delete=models.PROTECT)),
            ("team", models.ForeignKey(to="desk.itteam",on_delete=models.PROTECT,null=True,blank=True,related_name='tickets')),
            ("assignee", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name='assigned_tickets')),
            ("creator", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ("status", models.CharField(max_length=12,choices=[('open','Open'),('assigned','Assigned'),('progress','In progress'),('waiting','Waiting'),('resolved','Resolved'),('closed','Closed')],default=Status.OPEN)),
            ("priority", models.CharField(max_length=12,choices=[(x,x.title()) for x in ['low','normal','high','critical']],default='normal')),
            ("created", models.DateTimeField(auto_now_add=True)),
            ("first_response_at", models.DateTimeField(null=True,blank=True)),
            ("escalated_at", models.DateTimeField(null=True,blank=True)),
            ("resolved_at", models.DateTimeField(null=True,blank=True)),
            ("sla_hours", models.PositiveIntegerField(null=True,blank=True)),
            ("rating", models.PositiveSmallIntegerField(null=True,blank=True,choices=[(n,str(n)) for n in range(1,6)])),
        ], options={'indexes':[models.Index(fields=['team','status','created'],name='desk_ticket_team_status_idx'),models.Index(fields=['department','created'],name='desk_ticket_dept_created_idx'),models.Index(fields=['status','created'],name='desk_ticket_status_created_idx')]}),
        migrations.CreateModel(name='Transfer',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("ticket", models.ForeignKey(to="desk.ticket",on_delete=models.PROTECT,related_name='transfers')),
            ("actor", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ("previous", models.ForeignKey(to="desk.itteam",on_delete=models.PROTECT,null=True,related_name='+')),
            ("current", models.ForeignKey(to="desk.itteam",on_delete=models.PROTECT,related_name='+')),
            ("created", models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name='Reply',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("ticket", models.ForeignKey(to="desk.ticket",on_delete=models.CASCADE,related_name='replies')),
            ("author", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ("body", models.TextField()),
            ("internal", models.BooleanField(default=False)),
            ("created", models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name='Audit',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("ticket", models.ForeignKey(to="desk.ticket",on_delete=models.PROTECT)),
            ("actor", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ("previous", models.CharField(max_length=12)),
            ("current", models.CharField(max_length=12)),
            ("created", models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name='Assignment',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("ticket", models.ForeignKey(to="desk.ticket",on_delete=models.PROTECT,related_name='assignments')),
            ("actor", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='+')),
            ("previous", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,related_name='+')),
            ("current", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,related_name='+')),
            ("created", models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name='Notification',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("recipient", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='desk_notifications')),
            ("ticket", models.ForeignKey(to="desk.ticket",on_delete=models.CASCADE)),
            ("message", models.CharField(max_length=180)),
            ("created", models.DateTimeField(auto_now_add=True)),
            ("read", models.BooleanField(default=False)),
        ]),
        migrations.CreateModel(name='Attachment',fields=[
            ("id", models.UUIDField(primary_key=True,serialize=False,default=uuid.uuid4,editable=False)),
            ("ticket", models.ForeignKey(to="desk.ticket",on_delete=models.CASCADE,related_name='attachments')),
            ("uploader", models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ("name", models.CharField(max_length=180)),
            ("content", models.BinaryField(editable=False)),
            ("size", models.PositiveIntegerField()),
            ("created", models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name='Branding',fields=[
            ("id", models.PositiveSmallIntegerField(primary_key=True,serialize=False,default=1,editable=False)),
            ("company_name", models.CharField(max_length=80,default='LIGHT')),
            ("primary", models.CharField(max_length=7,default='#6366F1')),
            ("secondary", models.CharField(max_length=7,default='#111827')),
            ("accent", models.CharField(max_length=7,default='#2DD4BF')),
            ("logo", models.BinaryField(null=True,blank=True,editable=False)),
        ]),
        migrations.CreateModel(name='EmailOutbox',fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ("notification", models.OneToOneField(to="desk.notification",on_delete=models.CASCADE)),
            ("state", models.CharField(max_length=12,default='queued',choices=[(s,s) for s in ('queued','sent','failed','cancelled')])),
            ("attempts", models.PositiveSmallIntegerField(default=0)),
            ("next_attempt", models.DateTimeField(default=timezone.now)),
            ("sent_at", models.DateTimeField(null=True,blank=True)),
            ("last_error", models.CharField(max_length=120,blank=True)),
        ], options={'indexes':[models.Index(fields=['state','next_attempt'],name='desk_email_state_attempt_idx')]}),
    ]
