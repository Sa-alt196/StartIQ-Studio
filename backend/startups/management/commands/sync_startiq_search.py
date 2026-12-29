"""Manually refresh the dedicated, local demo index using approved profiles only."""
import json
import os
from uuid import uuid4

import httpx
from django.core.management.base import BaseCommand, CommandError

from startups.search_index import INDEX, client
from startups.views import visible


class Command(BaseCommand):
    help = 'Refresh the local startiq-public-v1 index from the approved startup directory.'

    def handle(self, **options):
        if not os.environ.get('STARTIQ_OPENSEARCH_PORT'):
            raise CommandError('Set STARTIQ_OPENSEARCH_PORT to your local OpenSearch HTTP port.')
        generation = uuid4().hex
        count = 0
        try:
            with client(20) as api:
                if api.head('').status_code == 404:
                    api.put('', json={
                        'settings': {'number_of_shards': 1, 'number_of_replicas': 0},
                        'mappings': {'properties': {'startiq_batch': {'type': 'keyword'}}},
                    }).raise_for_status()
                batch = []
                for startup in visible().iterator(chunk_size=100):
                    doc = {k: getattr(startup, k) for k in (
                        'name', 'industry', 'location', 'services', 'description')}
                    doc['technologies'] = [t.name for t in startup.technologies.all()]
                    doc['startiq_batch'] = generation
                    batch.extend([json.dumps({'index': {'_id': str(startup.pk)}}), json.dumps(doc)])
                    count += 1
                    if len(batch) >= 200:
                        self.write_batch(api, batch)
                        batch.clear()
                if batch:
                    self.write_batch(api, batch)
                api.post('_refresh').raise_for_status()
                # Only remove old documents written by this command in our dedicated index.
                result = api.post('_delete_by_query?refresh=true', json={'query': {'bool': {
                    'filter': [{'exists': {'field': 'startiq_batch'}}],
                    'must_not': [{'term': {'startiq_batch': generation}}],
                }}}).raise_for_status().json()
                if result.get('failures') or result.get('timed_out'):
                    raise CommandError('Index cleanup incomplete. Run the sync again.')
        except (httpx.HTTPError, ValueError) as exc:
            raise CommandError('OpenSearch sync failed. Check the local port and index.') from exc
        self.stdout.write(f'Indexed {count} approved startups in {INDEX}.')

    @staticmethod
    def write_batch(api, batch):
        data = api.post('_bulk', content=('\n'.join(batch) + '\n').encode(),
                        headers={'Content-Type': 'application/x-ndjson'}).raise_for_status().json()
        if data.get('errors', True):
            raise CommandError('Bulk indexing reported errors. No stale entries were removed.')
