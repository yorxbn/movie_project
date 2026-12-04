import ast
import csv
from pathlib import Path
from collections import defaultdict
from apps.recommendations.model import build_text_index, recommend_similar


DATA_DIR = Path(__file__).resolve().parents[3] / "archive"

# юджел + vibecode
def load_movies():
    with open(DATA_DIR / "links_small.csv", encoding="utf-8", newline="") as file:
        tmdb_ids = {row["tmdbId"] for row in csv.DictReader(file) if row["tmdbId"].isdigit()}

    movies = {}
    with open(DATA_DIR / "movies_metadata.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["id"] not in tmdb_ids:
                continue
            genres = ast.literal_eval(row["genres"]) if row["genres"] else []
            movies[int(row["id"])] = {
                "id": int(row["id"]),
                "genres": [item["name"] for item in genres],
                "directors": [],
                "description": row["overview"],
                "external_rating": float(row["vote_average"]) if row["vote_average"] else None,
                "external_vote_count": int(row["vote_count"]) if row["vote_count"] else None,
            }

    with open(DATA_DIR / "credits.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            movie = movies.get(int(row["id"]))
            if movie is None:
                continue
            crew = ast.literal_eval(row["crew"]) if row["crew"] else []
            movie["directors"] = [person["name"] for person in crew if person.get("job") == "Director"]

    return list(movies.values())

def load_liked_movies():
    with open(DATA_DIR / "links_small.csv", encoding="utf-8", newline="") as file:
        tmdb_by_movielens = {
            row["movieId"]: int(row["tmdbId"])
            for row in csv.DictReader(file)
            if row["tmdbId"].isdigit()
        }

    liked = defaultdict(set)
    with open(DATA_DIR / "ratings_small.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if float(row["rating"]) >= 4 and row["movieId"] in tmdb_by_movielens:
                liked[int(row["userId"])].add(tmdb_by_movielens[row["movieId"]])
    return liked

# my
def hit_rate(movies, liked, limit=10, **weights):
    catalog_ids = {movie["id"] for movie in movies}
    hits = 0
    checked = 0
    text_index = build_text_index(movies)
    for user_id, movie_ids in liked.items():
        movie_ids = sorted(movie_ids & catalog_ids)
        if len(movie_ids) < 2:
            continue
        source_id = movie_ids[0]
        recommendations = recommend_similar(
            source_id, movies, limit=limit, text_index=text_index, **weights
        )
        if set(recommendations) & set(movie_ids[1:]):
            hits += 1
        checked += 1

    return hits / checked, checked


if __name__ == "__main__":
    rate, checked = hit_rate(load_movies(), load_liked_movies())
    print(f"Проверено зрителей: {checked}")
    print(f"Доля попаданий: {rate:.1%}")