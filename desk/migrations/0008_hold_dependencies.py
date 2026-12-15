from django.conf import settings
from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('desk','0007_team_sla'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.AlterField(model_name='ticket',name='status',field=models.CharField(max_length=12,choices=[('open','Open'),('assigned','Assigned'),('progress','In progress'),('waiting','Waiting'),('hold','On hold'),('resolved','Resolved'),('closed','Closed')],default='open')),
        migrations.AlterField(model_name='statusrestriction',name='previous',field=models.CharField(max_length=12,choices=[('open','Open'),('assigned','Assigned'),('progress','In progress'),('waiting','Waiting'),('hold','On hold'),('resolved','Resolved'),('closed','Closed')])),
        migrations.AlterField(model_name='statusrestriction',name='current',field=models.CharField(max_length=12,choices=[('open','Open'),('assigned','Assigned'),('progress','In progress'),('waiting','Waiting'),('hold','On hold'),('resolved','Resolved'),('closed','Closed')])),
        migrations.CreateModel(name='TicketDependency',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('ticket',models.ForeignKey(to='desk.ticket',on_delete=models.PROTECT,related_name='dependencies')),
            ('kind',models.CharField(max_length=12,choices=[('vendor','External vendor'),('team','Internal IT team'),('parts','Spare parts'),('approval','Approval'),('user','User availability'),('other','Other')])),
            ('responsible',models.CharField(max_length=150)),
            ('reason',models.TextField()),
            ('due_at',models.DateTimeField()),
            ('created_by',models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='+')),
            ('created',models.DateTimeField(auto_now_add=True)),
            ('completed_at',models.DateTimeField(null=True,blank=True)),
            ('completed_by',models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='+')),
            ('completion_notes',models.TextField(blank=True)),
            ('reminded_at',models.DateTimeField(null=True,blank=True)),
        ],options={'indexes':[models.Index(fields=['completed_at','due_at'],name='desk_dep_due_idx')]}),
        migrations.CreateModel(name='DependencyFollowup',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('dependency',models.ForeignKey(to='desk.ticketdependency',on_delete=models.PROTECT,related_name='followups')),
            ('actor',models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ('notes',models.TextField()),
            ('created',models.DateTimeField(auto_now_add=True)),
        ]),
    ]
