from django.db.models import Count

from apps.ratings.models import Rating
from .model import build_text_index, recommend_for_user, recommend_similar

_text_index_cache = None


def get_text_index(catalog):
    global _text_index_cache
    # Ключ кеша
    cache_key = tuple(
        (movie["id"], movie.get("description") or "")
        for movie in catalog
    )
    cached = _text_index_cache
    if cached is not None and cached[0] == cache_key:
        return cached[1]

    # Пересчёт TF-IDF
    text_index = build_text_index(catalog)
    _text_index_cache = (cache_key, text_index)
    return text_index


def get_recommendations(movie_id, movies, limit=5):
    catalog = [movie_to_direct(movie) for movie in movies]
    return recommend_similar(movie_id, catalog, limit=limit, text_index=get_text_index(catalog))


def get_user_recommendations(user, movies, limit=10):
    catalog = [movie_to_direct(movie) for movie in movies]
    # Оценки пользователя
    ratings = list(user.ratings.order_by("updated_at").values_list("movie_id", "value"))
    liked_ids = [movie_id for movie_id, value in ratings if value >= 4][-20:]
    rated_ids = {movie_id for movie_id, value in ratings}
    # Популярность у зрителей
    community_counts = dict(
        Rating.objects.filter(value__gte=4).values_list("movie_id").annotate(count=Count("id"))
    )
    return recommend_for_user(
        liked_ids, rated_ids, catalog, limit=limit,
        community_counts=community_counts, text_index=get_text_index(catalog),
    )


# Данные для алгоритма
def movie_to_direct(movie):
    return{
        "id": movie.id,
        "genres": [genre.name for genre in movie.genres.all()],
        "directors": [director.name for director in movie.directors.all()],
        "description": movie.description,
        "external_rating": movie.external_rating,
        "external_vote_count": movie.external_vote_count,
    }
