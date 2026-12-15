from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator
class Migration(migrations.Migration):
    dependencies=[('desk','0006_profile_leadership_roles')]
    operations=[
        migrations.AddField(model_name='ticket',name='acknowledged_at',field=models.DateTimeField(null=True,blank=True)),
        migrations.AddField(model_name='ticket',name='attended_at',field=models.DateTimeField(null=True,blank=True)),
        migrations.AddField(model_name='ticket',name='attendance_policy',field=models.JSONField(default=dict,blank=True)),
        migrations.CreateModel(name='TeamSLAPolicy',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('team',models.ForeignKey(to='desk.itteam',on_delete=models.PROTECT)),
            ('priority',models.CharField(max_length=12,choices=[('low','Low'),('normal','Normal'),('high','High'),('critical','Critical')])),
            ('acknowledgement_minutes',models.PositiveIntegerField(default=15,validators=[MinValueValidator(1),MaxValueValidator(10080)])),
            ('attendance_minutes',models.PositiveIntegerField(default=30,validators=[MinValueValidator(1),MaxValueValidator(10080)])),
            ('resolution_hours',models.PositiveIntegerField(default=24,validators=[MinValueValidator(1),MaxValueValidator(8760)])),
            ('manager_delay_minutes',models.PositiveIntegerField(default=15,validators=[MaxValueValidator(10080)])),
            ('head_delay_minutes',models.PositiveIntegerField(default=30,validators=[MaxValueValidator(10080)])),
            ('cio_delay_minutes',models.PositiveIntegerField(default=60,validators=[MaxValueValidator(10080)])),
        ],options={'constraints':[models.UniqueConstraint(fields=['team','priority'],name='desk_team_priority_sla')]}),
        migrations.CreateModel(name='SLAEscalation',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('ticket',models.ForeignKey(to='desk.ticket',on_delete=models.PROTECT,related_name='sla_events')),
            ('milestone',models.CharField(max_length=16)),
            ('level',models.CharField(max_length=12)),
            ('created',models.DateTimeField(auto_now_add=True)),
        ],options={'constraints':[models.UniqueConstraint(fields=['ticket','milestone','level'],name='desk_sla_event_unique')]}),
    ]
