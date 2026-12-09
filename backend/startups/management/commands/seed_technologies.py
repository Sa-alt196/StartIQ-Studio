from django.core.management.base import BaseCommand
from django.db import transaction
from startups.catalog import DEFAULTS
from startups.models import Technology

class Command(BaseCommand):
    help = 'Add missing catalog technologies without changing existing names, categories or links.'
    @transaction.atomic
    def handle(self,*args,**options):
        added=0
        for category,names in DEFAULTS.items():
            for name in names:
                if not Technology.objects.filter(name__iexact=name).exists():
                    Technology.objects.create(name=name,category=category)
                    added+=1
        self.stdout.write(self.style.SUCCESS(f'Catalog ready. Added {added} technologies.'))
