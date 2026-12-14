from django.contrib import admin
from .models import Department,Profile,Ticket,Reply,Audit,ITTeam,Transfer
admin.site.register([Department,Profile,Ticket,Reply,ITTeam])
@admin.register(Audit,Transfer)
class AuditAdmin(admin.ModelAdmin):
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
