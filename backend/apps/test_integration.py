"""Regression checks for Mohani's contributions using StartIQ's real HTTP contract."""
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from startups.models import Startup, Technology
from .comparisons.models import Comparison
from .recommendations.models import Recommendation
from .search.models import SearchHistory

V1 = '/api/v1/'


def post(c, url, data):
    token = c.get('/api/auth/csrf/').json()['csrfToken']
    return c.post(url, data, content_type='application/json', HTTP_X_CSRFTOKEN=token)


class IntegrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pw = 'Acorn!directory82-Example'
        cls.viewer, cls.owner, cls.other = [
            get_user_model().objects.create_user(username=s, email=s+'@example.org', password=cls.pw)
            for s in ('alice', 'ben', 'cam')
        ]
        cls.a, cls.b, cls.private = [
            Startup.objects.create(name=s, industry='Fintech', location='Pune', owner=cls.owner,
                                   description='Payments', is_verified=(s!='Pending'))
            for s in ('Alpha', 'Beta', 'Pending')
        ]
        cls.a.technologies.add(Technology.objects.create(name='Django',category='Backend'))
        cls.b.technologies.add(Technology.objects.create(name='React',category='Frontend'))

    def member(self, name='alice'):
        c = Client(enforce_csrf_checks=True)
        r = post(c, V1+'auth/login/', {'email': name.upper()+'@example.org', 'password': self.pw})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['user']['username'], name)
        return c

    def test_legacy_and_v1_share_the_same_account(self):
        c = self.member()
        self.assertEqual(c.get('/api/auth/me/').json()['user']['id'], self.viewer.pk)
        self.assertEqual(post(c, V1+'auth/logout/', {}).status_code, 200)
        self.assertEqual(c.get(V1+'search-history/').status_code, 401)
        self.assertEqual(post(c, '/api/auth/login/', {'username':'alice', 'password':self.pw}).status_code, 200)
        self.assertEqual(c.get(V1+'auth/me/').json()['user']['username'], 'alice')

    def test_duplicate_email_cannot_select_account(self):
        c = Client(enforce_csrf_checks=True)
        r = post(c, V1+'auth/register/', {'username':'newaccount', 'email':'Alice@example.org',
                                         'role':'user','password':self.pw})
        self.assertEqual(r.status_code, 400)
        get_user_model().objects.create_user(username='duplicate', email='alice@example.org')
        self.assertEqual(post(c,V1+'auth/login/',{'email':'alice@example.org','password':self.pw}).status_code,401)

    def test_member_endpoints_require_login_and_csrf(self):
        c = self.member()
        for route in ['search-history/', 'comparisons/', 'inquiries/', 'recommendations/']:
            self.assertEqual(self.client.get(V1+route).status_code, 401)
            self.assertEqual(c.post(V1+route,{},content_type='application/json').status_code,403)

    def test_filter_compatibility(self):
        for url in ['/api/startups/', '/api/v1/startups/']:
            self.assertEqual(self.client.get(url,{'tech':'Django,React'}).json()['count'],0)
            opts={'city':'pune','tech':'React,Django','match':'any'}
            self.assertEqual(self.client.get(url,opts).json()['count'],2)
            self.assertEqual(self.client.get(url,dict(opts,city='Delhi')).json()['count'],0)

    def test_comparison_scope_visibility_and_duplicate_validation(self):
        c=self.member()
        path=V1+'comparisons/'
        for ids in [[self.a.pk]*2, [self.private.pk,self.b.pk], [self.a.pk], [self.a.pk,9999]]:
            self.assertEqual(post(c,path,{'startup_ids':ids}).status_code,400)
        self.assertFalse(Comparison.objects.exists())
        self.assertEqual(post(c,path,{'startup_ids':[self.b.pk,self.a.pk]}).status_code,201)
        self.assertEqual(len(c.get(path).json()['results']),1)
        self.assertFalse(self.member('cam').get(path).json()['results'])
        self.a.is_verified=False
        self.a.save()
        self.assertFalse(c.get(path).json()['results'])

    def test_inquiries_only_visible_to_sender_and_owner(self):
        c=self.member()
        path=V1+'inquiries/'
        for pk in [self.private.pk, 9999]:
            self.assertEqual(post(c,path,{'startup':pk,'message':'Hi'}).status_code,400)
        self.assertEqual(post(c,path,{'startup':self.a.pk,'message':'Please send details.'}).status_code,201)
        self.assertTrue(c.get(path).json()['results'][0]['sent'])
        self.assertFalse(self.member('ben').get(path).json()['results'][0]['sent'])
        self.assertEqual(self.member('cam').get(path).json()['results'],[])

    def test_history_is_explicit_and_private(self):
        c=self.member()
        url=V1+'search-history/'
        c.get('/api/startups/',{'q':'Alpha'})
        self.assertFalse(SearchHistory.objects.exists())
        self.assertEqual(post(c,url,{'query':'Django','user':self.other.pk}).status_code,201)
        self.assertEqual(c.get(url).json()['results'][0]['query'],'Django')
        self.assertFalse(self.member('cam').get(url).json()['results'])
        self.assertIn('no-store',c.get(url)['Cache-Control'])

    def test_recommendations_share_the_public_ranking(self):
        c=self.member()
        url=V1+'recommendations/'
        query='Pune and React'
        legacy=c.get('/api/recommend/',{'q':query}).json()['results']
        self.assertFalse(Recommendation.objects.exists())
        self.assertEqual(legacy[0]['name'],'Beta')
        self.assertEqual(len(legacy),2)
        self.assertEqual(post(c,url,{'requirement':query}).json()['results'],legacy)
        self.assertEqual(Recommendation.objects.get().user,self.viewer)
        self.assertEqual(self.member('cam').get(url).json()['results'],[])
