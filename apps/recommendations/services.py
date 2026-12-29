"""Rule-based matching (LLM nahi). Baad mein yahan LLM jod sakte ho."""
import re

from apps.startups.models import Startup


def mentioned(name, text):  # poora word match, "Java" != "JavaScript"
    return re.search(rf"(?<!\w){re.escape(name.lower())}(?!\w)", text.lower()) is not None


def recommend(text):
    results = []
    for s in Startup.objects.filter(status="approved").select_related("industry").prefetch_related("technologies"):
        matches = [t.name for t in s.technologies.all() if mentioned(t.name, text)]
        matches += [v for v in (s.industry.name, s.city) if mentioned(v, text)]
        if matches:
            results.append({"id": s.id, "name": s.name, "slug": s.slug,
                            "score": len(matches), "matched": matches})
    return sorted(results, key=lambda r: r["score"], reverse=True)[:5]
