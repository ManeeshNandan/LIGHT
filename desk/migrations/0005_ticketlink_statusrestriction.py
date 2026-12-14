from django.conf import settings
from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('desk','0004_ticket_revision'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='TicketLink',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('left',models.ForeignKey(to='desk.ticket',on_delete=models.PROTECT,related_name='links_left')),
            ('right',models.ForeignKey(to='desk.ticket',on_delete=models.PROTECT,related_name='links_right')),
            ('actor',models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=models.PROTECT)),
            ('created',models.DateTimeField(auto_now_add=True)),
        ],options={'constraints':[models.UniqueConstraint(fields=['left','right'],name='desk_unique_ticket_link'),models.CheckConstraint(condition=models.Q(left__lt=models.F('right')),name='desk_ordered_ticket_link')]}),
        migrations.CreateModel(name='StatusRestriction',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('previous',models.CharField(max_length=12,choices=[('open','Open'),('assigned','Assigned'),('progress','In progress'),('waiting','Waiting'),('resolved','Resolved'),('closed','Closed')])),
            ('current',models.CharField(max_length=12,choices=[('open','Open'),('assigned','Assigned'),('progress','In progress'),('waiting','Waiting'),('resolved','Resolved'),('closed','Closed')])),
        ],options={'constraints':[models.UniqueConstraint(fields=['previous','current'],name='desk_unique_status_restriction')]}),
    ]
