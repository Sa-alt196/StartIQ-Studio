"""MohaniGupta577's keyword matcher adapted to the single StartIQ directory."""
import re
from startups.views import visible, serialize


def mentioned(name, text):
    return bool(name and re.search(rf"(?<!\w){re.escape(name.lower())}(?!\w)", text.lower()))


def recommend(text):
    results = []
    for s in visible():
        matches = [t.name for t in s.technologies.all() if mentioned(t.name, text)]
        matches += [v for v in (s.industry, s.location) if mentioned(v, text)]
        if matches:
            results.append({**serialize(s), 'score': len(matches), 'matched': matches,
                            'reason': 'Matches: ' + ', '.join(matches)})
    return sorted(results, key=lambda r: r['score'], reverse=True)[:5]
