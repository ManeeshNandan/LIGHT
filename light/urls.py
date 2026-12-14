from django.urls import path
from django.contrib import admin
from desk import views
urlpatterns=[path('admin/',admin.site.urls),path('api/tickets/',views.tickets),path('api/tickets/<uuid:pk>/',views.detail)]
