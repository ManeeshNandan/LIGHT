from django.urls import path
from django.contrib import admin
from desk import views
urlpatterns=[path('api/reports/tickets.csv',views.export_tickets),path('api/tickets/<uuid:pk>/attachments/',views.upload_attachment),path('api/tickets/<uuid:pk>/attachments/<uuid:aid>/',views.download_attachment),path('api/sla/',views.sla_policies),path('api/notifications/',views.notifications),path('api/teams/',views.teams),path('api/insights/',views.insights),path('admin/',admin.site.urls),path('api/tickets/',views.tickets),path('api/tickets/<uuid:pk>/',views.detail)]
