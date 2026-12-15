from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[('desk','0005_ticketlink_statusrestriction')]
    operations=[migrations.AlterField(model_name='profile',name='role',field=models.CharField(max_length=12,choices=[('employee','Employee'),('agent','IT Agent'),('manager','IT Manager'),('supervisor','IT Supervisor'),('head','IT Head'),('cio','CIO'),('admin','IT Admin')],default='employee'))]
