from .models import CategoryField

def field_schema():
    return list(CategoryField.objects.filter(active=True,category__active=True).values('category_id','key','label','field_type','options','required'))

def validate_specifications(category,raw):
    if not isinstance(raw,dict) or len(raw)>100:
        raise ValueError('Invalid specifications')
    fields=list(CategoryField.objects.filter(category=category,active=True)) if category else []
    known={f.key for f in fields}
    if set(raw)-known:raise ValueError('Unknown specification field')
    result={}
    for f in fields:
        value=raw.get(f.key)
        if value is None or value=='' or (isinstance(value,str) and not value.strip()):
            if f.required:raise ValueError(f.label+' is required')
            continue
        if f.field_type=='number':
            if type(value) is not int or not 0<=value<=1000000000:raise ValueError(f.label+' must be a non-negative integer up to 1000000000')
        elif not isinstance(value,str) or len(value)>500:raise ValueError(f.label+' must contain at most 500 characters')
        else:
            value=value.strip()
            if f.field_type=='choice' and value not in f.options:raise ValueError('Invalid choice for '+f.label)
        result[f.key]={'label':f.label,'value':value}
    return result
