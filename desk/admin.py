from django.contrib import admin
from .models import Department,Profile,Ticket,Reply,Audit,ITTeam,Transfer,Assignment,SLAPolicy,Branding,Category,EmailOutbox,TicketTemplate,ReplyTemplate,TicketLink,StatusRestriction,TeamSLAPolicy,SLAEscalation,TicketDependency,DependencyFollowup,ReopenEvent,CategoryField
admin.site.register([Department,Profile,Ticket,Reply,ITTeam,SLAPolicy,Branding,Category])
@admin.register(Audit,Transfer,Assignment)
class AuditAdmin(admin.ModelAdmin):
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False

@admin.register(EmailOutbox)
class OutboxAdmin(admin.ModelAdmin):
    list_display=('id','state','attempts','next_attempt','sent_at')
    list_filter=('state',)
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False

@admin.register(TicketTemplate,ReplyTemplate)
class TemplateAdmin(admin.ModelAdmin):
    list_display=('name','team','active')
    list_filter=('team','active')
    search_fields=('name',)

admin.site.register(StatusRestriction)
@admin.register(TicketLink)
class TicketLinkAdmin(AuditAdmin):
    list_display=('left','right','actor','created')

@admin.register(TeamSLAPolicy)
class TeamSLAAdmin(admin.ModelAdmin):
    list_display=('team','priority','acknowledgement_minutes','attendance_minutes','resolution_hours','manager_delay_minutes','head_delay_minutes','cio_delay_minutes')
    list_filter=('team','priority')
@admin.register(SLAEscalation)
class SLAEventAdmin(AuditAdmin):
    list_display=('ticket','milestone','level','created')

admin.site.register(TicketDependency,AuditAdmin)
admin.site.register(DependencyFollowup,AuditAdmin)

admin.site.register(ReopenEvent,AuditAdmin)

@admin.register(CategoryField)
class CategoryFieldAdmin(admin.ModelAdmin):
    list_display=('category','key','label','field_type','required','active','position')
    list_filter=('category','field_type','active','required')
    search_fields=('key','label')
