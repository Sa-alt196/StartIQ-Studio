from django.contrib import admin
from django.urls import path
from startups import views
from accounts import views as auth
from startups import profile as profiles
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/csrf/', auth.csrf),
    path('api/auth/register/', auth.register),
    path('api/auth/login/', auth.login),
    path('api/auth/logout/', auth.logout),
    path('api/auth/me/', auth.me),
    path('api/owner/startups/', auth.owner_startups),
    path('api/owner/startups/<int:pk>/', profiles.owner_detail),
    path('api/owner/startups/<int:pk>/delete/', profiles.owner_delete),
    path('api/startups/<int:pk>/<str:asset>/', profiles.asset),
    path('api/admin/pending/', auth.admin_pending),
    path('api/admin/approve/<int:pk>/', auth.admin_approve),
    path('api/health/', views.health),
    path('api/startups/', views.startup_list),
    path('api/recommend/', views.recommend),
]
