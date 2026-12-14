from django.contrib import admin
from .models import Department,Profile,Ticket,Reply,Audit
admin.site.register([Department,Profile,Ticket,Reply])
@admin.register(Audit)
class AuditAdmin(admin.ModelAdmin):
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
