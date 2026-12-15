from django.conf import settings
from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('desk','0008_hold_dependencies'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.AddField(model_name='ticket',name='origin',field=models.CharField(max_length=16,choices=[('request','Employee request'),('self','IT self-reported'),('monitoring','Proactive monitoring'),('preventive','Preventive work')],default='request')),
        migrations.AddField(model_name='ticket',name='reopen_count',field=models.PositiveIntegerField(default=0)),
        migrations.CreateModel(name='ReopenEvent',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('ticket',models.ForeignKey(to='desk.ticket',on_delete=models.PROTECT,related_name='reopen_events')),
            ('actor',models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ('previous_status',models.CharField(max_length=12)),
            ('reason',models.TextField()),
            ('previous_resolution',models.TextField(blank=True)),
            ('previous_resolved_at',models.DateTimeField(null=True,blank=True)),
            ('created',models.DateTimeField(auto_now_add=True)),
        ]),
    ]
