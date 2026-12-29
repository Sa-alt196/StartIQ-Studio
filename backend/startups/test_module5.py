import os
from unittest.mock import patch

from django.test import TestCase
from .models import Startup, Technology


class AdvancedSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def add(name, description, services='', **kwargs):
            return Startup.objects.create(
                name=name, description=description, services=services,
                industry=kwargs.get('industry', 'Fintech'),
                location=kwargs.get('location', 'Bengaluru'), is_verified=kwargs.get('public', True))
        cls.a = add('Acorn', 'Secure digital payments, Django', 'Mobile banking')
        cls.b = add('Beacon', 'Wallets and cards', 'Payment gateway integration')
        cls.c = add('Zenith', 'Digital payments and refunds', location='Pune')
        cls.private = add('Hidden', 'Digital payments', 'Private service', industry='Secret',
                          location='Private city', public=False)
        technologies = [('Python', 'Backend'), ('Django', 'Backend'), ('React', 'Frontend'),
                        ('PostgreSQL', 'Database'), ('AWS', 'Cloud'), ('Node.js', 'Backend')]
        p, d, r, db, aws, node = [Technology.objects.create(name=n, category=c) for n, c in technologies]
        cls.a.technologies.add(p, r)
        cls.b.technologies.add(p, d, r, db, aws)
        cls.c.technologies.add(node, aws)
        cls.private.technologies.add(p, d, r, db, aws)

    def setUp(self):
        env = patch.dict(os.environ, {'STARTIQ_OPENSEARCH_PORT': ''})
        env.start()
        self.addCleanup(env.stop)

    def query(self, path='/api/v1/startups/', **params):
        response = self.client.get(path, params)
        self.assertEqual(response.status_code, 200, response.content[:120])
        return response.json()

    def names(self, **params):
        return [x['name'] for x in self.query(**params)['results']]

    def test_service_keyword_with_fallback_only_for_missing_services(self):
        self.assertEqual(self.names(service='gateway PAYMENT'), ['Beacon'])
        self.assertEqual(self.names(service='refunds'), ['Zenith'])
        self.assertEqual(self.names(service='digital payments'), ['Zenith'])
        self.assertEqual(self.names(service='mobile'), ['Acorn'])

    def test_mixed_fields_and_multiple_stack_categories(self):
        self.assertEqual(self.names(q='cards', industry='FINTECH', location='bengaluru',
                                    service='payment', technology='Python', category='Cloud',
                                    stack=['AWS', 'React', 'PostgreSQL', 'Django']), ['Beacon'])

    def test_all_terms_required_and_duplicate_names_deduplicated(self):
        self.assertEqual(self.names(technology='PYTHON', stack=['python', 'React', 'Python']), ['Acorn', 'Beacon'])
        self.assertEqual(self.names(stack=['Node.js', 'Python']), [])
        self.assertEqual(self.names(q='Python + Django, React AWS'), ['Beacon'])
        self.assertEqual(self.names(q='Node.js'), ['Zenith'])
        self.assertEqual(self.names(q='Bengaluru missingword'), [])

    def test_relevance_tech_beats_mentions(self):
        self.assertEqual(self.names(q='django'), ['Beacon', 'Acorn'])
        self.assertEqual(self.names(q='DJANGO', sort='az'), ['Acorn', 'Beacon'])
        self.assertEqual(self.names(q='payment')[0], 'Beacon')

    def test_whole_name_beats_description(self):
        Startup.objects.create(name='Django', industry='Other', location='Test',
                               description='Demo', is_verified=True)
        self.assertEqual(self.names(q='django'), ['Django', 'Beacon', 'Acorn'])

    def test_sort_before_pagination(self):
        result = self.query(sort='tech', page_size=1)
        self.assertEqual(result['count'], 3)
        self.assertEqual(result['results'][0]['name'], 'Beacon')
        self.assertEqual(self.names(sort='za', page=2, page_size=2), ['Acorn'])
        self.assertEqual(self.names(sort='az', page=3, page_size=2), [])

    def test_visibility_results_counts_and_filters(self):
        data = self.query()
        self.assertNotIn('Private city', data['filters']['locations'])
        self.assertNotIn('Secret', data['filters']['industries'])
        self.assertEqual(self.query(q='private')['count'], 0)
        self.assertEqual(self.names(service='Private service'), [])
        self.assertEqual(self.names(stack=['Python', 'AWS']), ['Beacon'])

    def test_unverified_stale_index_hit_is_ignored(self):
        with patch('startups.search.ranked_ids', return_value=[self.private.pk, 123456, self.a.pk]):
            self.assertEqual(self.names(q='Django'), ['Beacon', 'Acorn'])
            self.assertEqual(self.names(q='payment', location='Pune'), ['Zenith'])

    def test_optional_index_breaks_ties_without_omitting_unindexed_results(self):
        with patch('startups.search.ranked_ids', return_value=[self.b.pk]):
            self.assertEqual(self.names(q='Python'), ['Beacon', 'Acorn'])

    def test_bad_index_configuration_falls_back_to_database(self):
        with patch.dict(os.environ, {'STARTIQ_OPENSEARCH_PORT': 'invalid'}):
            with self.assertLogs('startups.search_index', level='WARNING'):
                self.assertEqual(self.names(q='Django'), ['Beacon', 'Acorn'])

    def test_validation_on_both_endpoints(self):
        for path in ('/api/startups/', '/api/v1/startups/'):
            for values in ({'service': 'x'*121}, {'q': ' '.join(map(str, range(13)))},
                           {'stack': list(map(str, range(21)))}, {'page': 0}, {'page_size': 101},
                           {'sort': 'arbitrary'}, {'q': 'x'*201}):
                with self.subTest(path=path, values=values):
                    self.assertEqual(self.client.get(path, values).status_code, 400)

    def test_api_parity_and_schema(self):
        params = dict(service='gateway', q='Python', stack=['Django', 'React'])
        self.assertEqual(self.query('/api/startups/', **params), self.query(**params))
        schema = self.client.get('/api/v1/schema/', HTTP_ACCEPT='application/vnd.oai.openapi+json').json()
        names = {p['name'] for p in schema['paths']['/api/v1/startups/']['get']['parameters']}
        self.assertTrue({'service', 'sort', 'page', 'page_size', 'stack'} <= names)

    def test_no_duplicate_or_partial_technology_lists(self):
        data = self.query(q='Python', stack=['React', 'PostgreSQL'])
        self.assertEqual(data['count'], 1)
        self.assertEqual(set(data['results'][0]['technologies']), {'Django', 'React', 'PostgreSQL', 'Python', 'AWS'})

    def test_maximum_valid_input(self):
        query = ' '.join('word' + str(i) for i in range(12))
        self.assertEqual(self.names(q=query, stack=[str(i) for i in range(20)]), [])
