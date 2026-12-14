from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('desk','0001_initial')]
    operations=[migrations.AddField(model_name='ticket',name='resolution_reason',field=models.TextField(blank=True),preserve_default=True)]
