from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('desk','0010_category_specifications')]
    operations=[
        migrations.AddField(model_name='profile',name='email_notifications',field=models.BooleanField(default=True)),
        migrations.AddField(model_name='profile',name='browser_notifications',field=models.BooleanField(default=False)),
    ]
