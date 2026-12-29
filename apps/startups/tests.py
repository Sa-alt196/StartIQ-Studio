from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.startups.models import Industry, Startup


class StartupTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("o@test.com", "Strong@12345", role="owner")
        self.industry = Industry.objects.create(name="Fintech")

    def test_pending_startup_public_ko_nahi_dikhta(self):
        Startup.objects.create(owner=self.owner, name="A", description="x",
                               industry=self.industry, city="Pune")
        self.assertEqual(self.client.get("/api/v1/startups/").data["count"], 0)

    def test_login_aur_register_startup(self):
        login = self.client.post("/api/v1/auth/login/", {"email": "o@test.com", "password": "Strong@12345"})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.post("/api/v1/startups/", {"name": "B", "description": "x",
                               "industry": self.industry.id, "city": "Pune"})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["status"], "pending")
