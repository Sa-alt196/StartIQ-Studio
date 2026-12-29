from django.test import TestCase
from .models import Startup, Technology

class Module4Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tech = Technology.objects.create(name='Python',category='Backend')
        cls.public = Startup.objects.create(name='Public sample',industry='AI',location='Test',description='Test',is_verified=True)
        cls.public.technologies.add(cls.tech)
        cls.private = Startup.objects.create(name='Private sample',industry='AI',location='Test',description='Hidden',is_verified=False)
        cls.private.technologies.add(cls.tech)
    def test_directory_verified_only(self):
        response=self.client.get('/api/v1/startups/', {'technology':'Python'})
        self.assertEqual(response.status_code,200)
        self.assertEqual([r['id'] for r in response.json()['results']],[self.public.pk])
    def test_private_detail_hidden(self):
        self.assertEqual(self.client.get(f'/api/v1/startups/{self.private.pk}/').status_code,404)
    def test_public_detail(self):
        self.assertEqual(self.client.get(f'/api/v1/startups/{self.public.pk}/').json()['name'],'Public sample')
    def test_validation(self):
        self.assertEqual(self.client.get('/api/v1/startups/',{'q':'x'*201}).status_code,400)
    def test_technology_catalog(self):
        self.assertEqual(self.client.get('/api/v1/technologies/').json()['results'][0]['usage'],1)
    def test_schema(self):
        r=self.client.get('/api/v1/schema/', HTTP_ACCEPT='application/vnd.oai.openapi+json')
        self.assertEqual(r.status_code,200)
        self.assertIn('/api/v1/startups/',r.json()['paths'])
    def test_legacy_unchanged(self):
        self.assertEqual(self.client.get('/api/startups/').status_code,200)
        self.assertEqual(self.client.get('/api/auth/me/').status_code,401)
