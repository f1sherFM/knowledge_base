from django.core.management.base import BaseCommand

from core.tasks import warm_public_notes_cache


class Command(BaseCommand):
    help = "Заполняет кеш для публичного списка заметок."

    def handle(self, *args, **options):
        result = warm_public_notes_cache.delay()
        self.stdout.write(self.style.SUCCESS(f"Кеш обновлен: {result.get(timeout=5)}"))
