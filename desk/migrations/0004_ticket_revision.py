from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('desk','0003_tickettemplate_replytemplate')]
    operations=[migrations.AddField(model_name='ticket',name='revision',field=models.PositiveBigIntegerField(default=0))]
