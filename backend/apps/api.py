"""Merged URL registrations from config/api.py at c40a4e7.

The existing Module 4 router still owns /startups/ and /technologies/.
Both login URL families use StartIQ's existing CSRF and JWT cookie contract.
"""
from django.urls import path
from accounts import views as acc
from .comparisons.views import CompareView
from .inquiries.views import InquiryView
from .recommendations.views import RecommendView
from .search.views import HistoryView

urlpatterns = [
    path('auth/csrf/', acc.csrf),
    path('auth/register/', acc.register),
    path('auth/login/', acc.login),
    path('auth/me/', acc.me),
    path('auth/logout/', acc.logout),
    path('comparisons/', CompareView.as_view()),
    path('inquiries/', InquiryView.as_view()),
    path('recommendations/', RecommendView.as_view()),
    path('search-history/', HistoryView.as_view()),
]
