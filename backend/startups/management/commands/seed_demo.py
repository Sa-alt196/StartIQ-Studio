from django.core.management.base import BaseCommand
from django.db import transaction
from startups.models import Startup, Technology

DATA = [
    ('FinNova Labs (Demo)', 'Fintech', 'Bengaluru', 'Digital payments and secure financial software.', ['Python','Django','React','PostgreSQL','AWS']),
    ('CloudNest (Demo)', 'Cloud', 'Mangaluru', 'Cloud migration and scalable API services.', ['Python','FastAPI','Docker','AWS','Redis']),
    ('HealthBridge (Demo)', 'Healthcare', 'Bengaluru', 'Healthcare portals and appointment management.', ['Python','Django','React','PostgreSQL']),
    ('LearnSphere (Demo)', 'Edtech', 'Mysuru', 'Learning platforms and educational dashboards.', ['JavaScript','React','Node.js','MongoDB']),
    ('GreenGrid (Demo)', 'CleanTech', 'Pune', 'Energy monitoring and analytics.', ['Python','Flask','React','PostgreSQL','Azure']),
    ('DataOrbit (Demo)', 'AI', 'Hyderabad', 'Data analytics and machine learning prototypes.', ['Python','FastAPI','Redis','PostgreSQL','Docker']),
]
CATEGORIES = {'Python':'Backend','Django':'Backend','FastAPI':'Backend','Flask':'Backend','React':'Frontend','JavaScript':'Frontend','Node.js':'Backend','PostgreSQL':'Database','MongoDB':'Database','Redis':'Database','AWS':'Cloud','Azure':'Cloud','Docker':'DevOps'}
class Command(BaseCommand):
    help = 'Load fictional demo records; not real or externally verified companies.'
    @transaction.atomic
    def handle(self, *args, **options):
        for name, industry, location, description, names in DATA:
            company, created = Startup.objects.get_or_create(name=name, defaults={'industry': industry, 'location': location, 'description': description, 'is_verified': True})
            if created: company.technologies.set([Technology.objects.get_or_create(name=n, defaults={'category': CATEGORIES[n]})[0] for n in names])
        self.stdout.write(self.style.SUCCESS('Loaded 6 fictional demo startups.'))
