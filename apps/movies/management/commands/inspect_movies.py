import csv
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = "Показать первый фильм из CSV-файла с фильмами"
    def handle(self, *args, **options):
        csv_path = settings.BASE_DIR / "data" / "raw" / "movies_metadata.csv"
        with open(csv_path, encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            movie = next(reader)
        self.stdout.write(f"ID: {movie['id']}")
        self.stdout.write(f"название: {movie['title']}")
        self.stdout.write(f"дата: {movie['release_date']}")


