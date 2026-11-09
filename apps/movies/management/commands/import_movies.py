import csv
import ast
from django.conf import settings
from django.core.management.base import BaseCommand
from apps.movies.models import Director, Genre, Movie
class Command(BaseCommand):
    help = "импортирутет фильмы связанные с оценками MovieLens"
    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true")
    def handle(self, *args, **options):
        data_dir = settings.BASE_DIR / "data" / "raw"
        with (data_dir/ "links_small.csv").open(encoding = "utf-8", newline="") as file:
            tmdb_ids = { row["tmdbId"] for row in csv.DictReader(file) if row["tmdbId"].isdigit()}
        created_count = 0
        updated_count=0
        processed_ids = set()
        with (data_dir / "movies_metadata.csv"). open(encoding = "utf-8", newline ="") as file:
            for row in csv.DictReader(file):
                if row["id"] not in tmdb_ids:
                    continue
                release_date = row["release_date"]
                year = (
                    int(release_date[:4])
                    if release_date[:4].isdigit()
                    else None
                )
                movie , created = Movie.objects.update_or_create(
                    source = "tmdb",
                    external_id = row["id"],
                    defaults = {
                        "title": row["title"],
                        "year": year,
                        "description": row["overview"],
                        "poster_path": row["poster_path"],
                        "external_rating": float(row["vote_average"]) if row["vote_average"] else None,
                        "external_vote_count": int(row["vote_count"]) if row["vote_count"] else None,
                    },
                )
                genres_data = ast.literal_eval(row["genres"]) if row["genres"] else []
                genres = []
                for item in genres_data:
                    genre, _ = Genre.objects.get_or_create(tmdb_id = item["id"], defaults = {"name": item["name"]})
                    genres.append(genre)
                movie.genres.set(genres)
                processed_ids.add(row["id"])
                if created:
                    created_count+=1
                else:
                    updated_count+=1
                if not options["all"] and created_count+updated_count >= 10:
                    break
        with (data_dir / "credits.csv").open(encoding = "utf-8", newline ="") as file:
            for row in csv.DictReader(file):
                if row["id"] not in processed_ids:
                    continue
                crew = ast.literal_eval(row["crew"]) if row["crew"] else []
                directors = []
                for person in crew:
                    if not isinstance(person, dict) or person.get("job")!="Director":
                        continue
                    director, _ = Director.objects.get_or_create(
                        tmdb_id = person["id"],
                        defaults = {"name":person["name"]},
                    )
                    directors.append(director)
                movie = Movie.objects.get(source="tmdb", external_id = row["id"])
                movie.directors.set(directors)
        self.stdout.write(f"создано фильмов: {created_count}, обновлено фильмов: {updated_count}")