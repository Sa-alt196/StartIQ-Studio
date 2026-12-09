from django.test import TestCase
from django.core.management import call_command
from .models import Startup

class StartupTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo')
        Startup.objects.create(name='Hidden', industry='Fintech', location='Bengaluru', description='Python', is_verified=False)
    def test_list(self):
        self.assertEqual(len(self.client.get('/api/startups/').json()['results']), 6)
    def test_search(self):
        rows = self.client.get('/api/startups/', {'q':'Python AWS', 'industry':'Fintech'}).json()['results']
        self.assertEqual([r['name'] for r in rows], ['FinNova Labs (Demo)'])
    def test_recommend(self):
        data = self.client.get('/api/recommend/', {'q':'Fintech Python AWS'}).json()
        self.assertEqual(data['results'][0]['name'], 'FinNova Labs (Demo)')
    def test_empty_recommendation(self):
        self.assertEqual(self.client.get('/api/recommend/').status_code, 400)
