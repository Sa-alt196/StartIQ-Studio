from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts import views as acc
from apps.comparisons.views import CompareView
from apps.inquiries.views import InquiryView
from apps.recommendations.views import RecommendView
from apps.search.views import HistoryView
from apps.startups import views as st
from apps.technologies import views as tech

router = DefaultRouter()  # CRUD URLs apne aap banata hai
router.register("startups", st.StartupViewSet, basename="startup")
router.register("industries", st.IndustryViewSet)
router.register("services", st.ServiceViewSet)
router.register("categories", tech.CategoryViewSet)
router.register("technologies", tech.TechnologyViewSet)

urlpatterns = [
    path("auth/register/", acc.RegisterView.as_view()),
    path("auth/login/", acc.LoginView.as_view()),
    path("auth/refresh/", acc.RefreshView.as_view()),
    path("auth/logout/", acc.LogoutView.as_view()),
    path("auth/me/", acc.MeView.as_view()),
    path("comparisons/", CompareView.as_view()),
    path("inquiries/", InquiryView.as_view()),
    path("recommendations/", RecommendView.as_view()),
    path("search-history/", HistoryView.as_view()),
] + router.urls
