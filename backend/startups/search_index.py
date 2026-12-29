"""Optional OpenSearch ranking. Only a local, explicitly configured index is queried."""
import logging
import os

import httpx

INDEX = 'startiq-public-v1'
logger = logging.getLogger(__name__)


def client(timeout):
    port = int(os.environ['STARTIQ_OPENSEARCH_PORT'])
    if not 1 <= port <= 65535:
        raise ValueError('Invalid local OpenSearch port')
    return httpx.Client(base_url=f'http://127.0.0.1:{port}/{INDEX}/',
                        timeout=timeout, trust_env=False, follow_redirects=False)


def ranked_ids(query):
    if not os.environ.get('STARTIQ_OPENSEARCH_PORT'):
        return []
    try:
        with client(1.5) as api:
            response = api.post('_search', json={
                'size': 100, '_source': False,
                'query': {'multi_match': {
                    'query': query,
                    'fields': ['name^5', 'technologies^4', 'industry^3',
                               'location^2', 'services^2', 'description'],
                    'type': 'cross_fields', 'operator': 'and',
                }},
            })
            response.raise_for_status()
            result = response.json()
            if result.get('timed_out') or result.get('_shards', {}).get('failed', 0):
                raise ValueError('Incomplete index response')
            hits = result['hits']['hits'][:100]
            ids = [int(hit['_id']) for hit in hits]
            return list(dict.fromkeys(pk for pk in ids if 0 < pk < 2**63))
    except (httpx.HTTPError, TypeError, ValueError, KeyError, AttributeError, OverflowError):
        logger.warning('OpenSearch unavailable. Using database ranking.')
        return []
