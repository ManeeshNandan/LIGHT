from django.urls import path
from django.contrib import admin
from desk import views
urlpatterns=[path('api/sla/',views.sla_policies),path('api/notifications/',views.notifications),path('api/teams/',views.teams),path('api/insights/',views.insights),path('admin/',admin.site.urls),path('api/tickets/',views.tickets),path('api/tickets/<uuid:pk>/',views.detail)]
