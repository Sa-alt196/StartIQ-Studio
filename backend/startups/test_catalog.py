from django.test import TestCase
from django.core.management import call_command
from django.contrib.auth import get_user_model
from .models import Startup, Technology

class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo')
        call_command('seed_technologies')
    def test_catalog_includes_unused_and_counts_public_only(self):
        t=Technology.objects.get(name='LangChain')
        s=Startup.objects.create(name='Private test',industry='AI',location='Test',description='Private')
        s.technologies.add(t)
        data=self.client.get('/api/startups/').json()
        entry=next(x for x in data['catalog'] if x['name']=='LangChain')
        self.assertEqual(entry['category'],'AI')
        self.assertEqual(entry['usage'],0)
    def test_all_selected(self):
        rows=self.client.get('/api/startups/?stack=Python&stack=Django&stack=AWS').json()['results']
        self.assertEqual([x['name'] for x in rows],['FinNova Labs (Demo)'])
    def test_category(self):
        rows=self.client.get('/api/startups/?category=Cloud').json()['results']
        self.assertEqual(len(rows),3)
    def test_seed_idempotent(self):
        count=Technology.objects.count()
        call_command('seed_technologies')
        self.assertEqual(Technology.objects.count(),count)
    def test_admin_requires_login(self):
        self.assertEqual(self.client.get('/admin/startups/technology/').status_code,302)
    def test_linked_technology_cannot_be_deleted_by_admin(self):
        admin=get_user_model().objects.create_superuser(username='catalogadmin',password='a-unique-test-password')
        self.client.force_login(admin)
        t=Technology.objects.get(name='Python')
        self.assertEqual(self.client.post(f'/admin/startups/technology/{t.pk}/delete/',{'post':'yes'}).status_code,403)
        self.assertTrue(Technology.objects.filter(pk=t.pk).exists())
