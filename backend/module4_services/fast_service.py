from typing import Annotated
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, StringConstraints
from .upstream import fetch, UpstreamUnavailable, NotFound

app = FastAPI(title='StartIQ Matching API', version='1.0.0')
Requirement = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]

class MatchRequest(BaseModel):
    q: Requirement

@app.get('/health')
def health():
    return {'status':'ok','service':'StartIQ FastAPI'}

def match(q):
    try:
        # Reuse the existing ranking and verified-only records, without copying the database.
        return fetch('/api/recommend/', {'q':q})
    except (UpstreamUnavailable, NotFound) as exc:
        raise HTTPException(503, 'Django matching service unavailable') from exc

@app.get('/recommend', description='Existing keyword matching, not generative AI. Compatible with the current React Match page.')
def recommend(q: Annotated[Requirement, Query()]):
    return match(q)

@app.post('/match', description='Validated natural-language input for keyword matching. LLM inference is reserved for Module 6.')
def match_request(payload: MatchRequest):
    return match(payload.q)

@app.get('/search')
def search(q: Annotated[str, Query(max_length=200)] = ''):
    try:
        return fetch('/api/v1/startups/', {'q':q})
    except (UpstreamUnavailable, NotFound) as exc:
        raise HTTPException(503, 'Django directory unavailable') from exc
