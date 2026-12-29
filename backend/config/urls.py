from django.contrib import admin
from django.urls import path
from startups import views
from accounts import views as auth
from accounts import google_oauth
from startups import profile as profiles
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/csrf/', auth.csrf),
    path('api/auth/register/', auth.register),
    path('api/auth/login/', auth.login),
    path('api/auth/logout/', auth.logout),
    path('api/auth/me/', auth.me),
    path('api/auth/google/status/', google_oauth.status),
    path('api/auth/google/start/', google_oauth.start),
    path('api/auth/google/callback/', google_oauth.callback),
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

# Module 4 routes do not replace existing endpoints.
from django.urls import include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
urlpatterns += [
    path('api/v1/', include('module4_api.urls')),
    path('api/v1/schema/', SpectacularAPIView.as_view(urlconf='module4_api.schema_urls'), name='module4-schema'),
    path('api/v1/docs/', SpectacularSwaggerView.as_view(url_name='module4-schema'), name='module4-docs'),
]

# Leave the original API and Module 4 routes in place.
urlpatterns += [path('api/v1/', include('apps.api'))]
