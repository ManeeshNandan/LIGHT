from django.contrib import admin
from .models import Department,Profile,Ticket,Reply,Audit,ITTeam,Transfer,Assignment,SLAPolicy,Branding,Category
admin.site.register([Department,Profile,Ticket,Reply,ITTeam,SLAPolicy,Branding,Category])
@admin.register(Audit,Transfer,Assignment)
class AuditAdmin(admin.ModelAdmin):
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
