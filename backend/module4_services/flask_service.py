from collections import Counter
from flask import Flask, jsonify
from .upstream import fetch, UpstreamUnavailable, NotFound

app = Flask(__name__)

@app.get('/health')
def health():
    return jsonify(status='ok', service='StartIQ Flask')

@app.get('/insights/<int:startup_id>')
def insights(startup_id):
    try:
        data = fetch(f'/api/v1/startups/{startup_id}/')
    except NotFound:
        return jsonify(error='Startup not found'), 404
    except UpstreamUnavailable:
        return jsonify(error='Django directory unavailable'), 503
    tech = data.get('technology_details', [])
    return jsonify(id=data['id'], name=data['name'], industry=data['industry'], location=data['location'],
                   technology_count=len(tech), categories=dict(Counter(t['category'] for t in tech)),
                   mode='deterministic_public_profile_summary')

@app.get('/summary')
def summary():
    try:
        data = fetch('/api/v1/startups/')
    except (NotFound, UpstreamUnavailable):
        return jsonify(error='Django directory unavailable'), 503
    rows=data['results']
    return jsonify(returned_startups=len(rows), limit=100, industries=dict(Counter(r['industry'] for r in rows)),
                   mode='summary_of_returned_public_directory')
