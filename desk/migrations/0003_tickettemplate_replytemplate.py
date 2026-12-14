from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('desk','0002_ticket_resolution_reason')]
    operations=[
        migrations.CreateModel(name='TicketTemplate',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('name',models.CharField(max_length=120,unique=True)),
            ('subject',models.CharField(max_length=150)),
            ('description',models.TextField()),
            ('team',models.ForeignKey(to='desk.itteam',on_delete=models.PROTECT)),
            ('category',models.ForeignKey(to='desk.category',on_delete=models.PROTECT,null=True,blank=True)),
            ('active',models.BooleanField(default=True)),
        ]),
        migrations.CreateModel(name='ReplyTemplate',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('name',models.CharField(max_length=120)),
            ('body',models.TextField()),
            ('team',models.ForeignKey(to='desk.itteam',on_delete=models.PROTECT)),
            ('active',models.BooleanField(default=True)),
        ]),
    ]
