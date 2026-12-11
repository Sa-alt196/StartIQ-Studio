import httpx

BASE = 'http://127.0.0.1:8000'

class UpstreamUnavailable(Exception): pass
class NotFound(Exception): pass

def fetch(path, params=None):
    try:
        with httpx.Client(base_url=BASE, timeout=5.0, trust_env=False) as client:
            response = client.get(path, params=params)
        if response.status_code == 404:
            raise NotFound()
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError('Expected object')
        return result
    except (httpx.HTTPError, ValueError) as exc:
        raise UpstreamUnavailable() from exc
