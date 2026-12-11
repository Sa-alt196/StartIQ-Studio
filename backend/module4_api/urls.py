from django.urls import path
from .views import StartupList, StartupDetail, TechnologyList
urlpatterns = [
    path('startups/', StartupList.as_view()),
    path('startups/<int:pk>/', StartupDetail.as_view()),
    path('technologies/', TechnologyList.as_view()),
]
