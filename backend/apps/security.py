"""Use the existing revocable StartIQ JWT cookie and Django's CSRF checks."""
from django.utils.cache import patch_cache_control
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from accounts.views import current_grant


class StartIQAuthentication(SessionAuthentication):
    def authenticate(self, request):
        grant = current_grant(request)
        if grant is None:
            return None
        self.enforce_csrf(request)
        return grant.user, grant

    def authenticate_header(self, request):
        return 'StartIQ'


class MemberView(APIView):
    authentication_classes = [StartIQAuthentication]
    permission_classes = [IsAuthenticated]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        patch_cache_control(response, private=True, no_store=True)
        return response
