import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from .fast_service import app as fast
from .flask_service import app as flask
from .upstream import UpstreamUnavailable, NotFound

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.fast = TestClient(fast)
        self.flask = flask.test_client()
    def test_health(self):
        self.assertEqual(self.fast.get('/health').status_code,200)
        self.assertEqual(self.flask.get('/health').status_code,200)
    def test_validation(self):
        self.assertEqual(self.fast.post('/match',json={'q':'  '}).status_code,422)
        self.assertEqual(self.fast.get('/recommend',params={'q':'x'*501}).status_code,422)
    @patch('module4_services.fast_service.fetch')
    def test_match(self, fetch):
        fetch.return_value={'mode':'keyword_matching_not_generative_ai','results':[]}
        r=self.fast.post('/match',json={'q':'Python'})
        self.assertEqual(r.status_code,200)
        fetch.assert_called_once_with('/api/recommend/', {'q':'Python'})
    @patch('module4_services.fast_service.fetch', side_effect=UpstreamUnavailable)
    def test_unavailable(self, fetch):
        self.assertEqual(self.fast.get('/recommend',params={'q':'Python'}).status_code,503)
    @patch('module4_services.flask_service.fetch')
    def test_insight(self, fetch):
        fetch.return_value={'id':1,'name':'Demo','industry':'AI','location':'Test','technology_details':[{'name':'Python','category':'Backend'}]}
        r=self.flask.get('/insights/1')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json['categories'],{'Backend':1})
    @patch('module4_services.flask_service.fetch', side_effect=NotFound)
    def test_private_or_missing(self, fetch):
        self.assertEqual(self.flask.get('/insights/42').status_code,404)
