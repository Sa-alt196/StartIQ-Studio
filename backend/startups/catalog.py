from django.db.models import Count, Q
from .models import Technology

CATEGORIES = ('Frontend', 'Backend', 'Database', 'Cloud', 'DevOps', 'AI', 'Other')
DEFAULTS = {
 'Frontend': ['React', 'JavaScript', 'TypeScript', 'HTML', 'CSS', 'Angular', 'Vue.js', 'Tailwind CSS'],
 'Backend': ['Python', 'Django', 'Flask', 'FastAPI', 'Node.js', 'Java', 'Spring Boot'],
 'Database': ['PostgreSQL', 'MongoDB', 'Redis', 'MySQL', 'SQLite', 'pgvector'],
 'Cloud': ['AWS', 'Azure', 'Google Cloud'],
 'DevOps': ['Docker', 'Kubernetes', 'Git', 'GitHub Actions', 'Nginx'],
 'AI': ['LangChain', 'LlamaIndex', 'Hugging Face', 'TensorFlow', 'PyTorch', 'LLM APIs', 'Sentence Transformers'],
}

def catalog():
    rows = Technology.objects.annotate(usage=Count('startups', filter=Q(startups__is_verified=True), distinct=True)).order_by('category','name')
    return [{'id': t.pk, 'name': t.name, 'category': t.category, 'usage': t.usage} for t in rows]
