from django.db import migrations, models

def seed_fields(apps,schema_editor):
    Category=apps.get_model('desk','Category')
    Field=apps.get_model('desk','CategoryField')
    definitions={
        'Hardware':[('device_type','Device type',True),('manufacturer','Manufacturer',False),('model_number','Model number',True),('serial_number','Serial number',False),('asset_id','Asset ID',False),('location','Location',True)],
        'Printer':[('manufacturer','Manufacturer',False),('model_number','Model number',True),('serial_number','Serial number',False),('asset_id','Asset ID',False),('ip_address','IP address',False)],
        'Software':[('application','Application name',True),('version','Software version',False),('operating_system','Operating system',False),('error_message','Error message',False)],
        'Network':[('location','Location',True),('ip_address','IP address',False),('device','Network device',False)],
        'SAP':[('module','SAP module',True),('transaction_code','Transaction code',False),('environment','System environment',False),('error_message','Error message',False)],
        'HIS':[('module','HIS module',True),('screen','Screen / functionality',False),('error_message','Error message',False)],
    }
    for name,fields in definitions.items():
        category=Category.objects.filter(name__iexact=name).order_by('pk').first()
        if category is None:category=Category.objects.create(name=name)
        for position,(key,label,required) in enumerate(fields):
            Field.objects.get_or_create(category=category,key=key,defaults={'label':label,'required':required,'position':position})

class Migration(migrations.Migration):
    dependencies=[('desk','0009_internal_reopening')]
    operations=[
        migrations.AddField(model_name='ticket',name='specifications',field=models.JSONField(default=dict,blank=True)),
        migrations.CreateModel(name='CategoryField',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('category',models.ForeignKey(to='desk.category',on_delete=models.PROTECT,related_name='specification_fields')),
            ('key',models.SlugField(max_length=60)),
            ('label',models.CharField(max_length=120)),
            ('field_type',models.CharField(max_length=12,choices=[('text','Text'),('number','Non-negative integer'),('choice','Choice')],default='text')),
            ('options',models.JSONField(default=list,blank=True)),
            ('required',models.BooleanField(default=False)),
            ('active',models.BooleanField(default=True)),
            ('position',models.PositiveSmallIntegerField(default=0)),
        ],options={'ordering':['position','pk'],'constraints':[models.UniqueConstraint(fields=['category','key'],name='desk_category_field_key')]}),
        migrations.RunPython(seed_fields,migrations.RunPython.noop),
    ]
