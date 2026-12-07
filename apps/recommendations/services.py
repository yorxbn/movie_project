from .model import build_text_index, recommend_similar

_text_index = None


def get_recommendations(movie_id, movies, limit=3):
    global _text_index
    catalog = [movie_to_direct(movie) for movie in movies]
    if _text_index is None or movie_id not in _text_index[0]:
        _text_index = build_text_index(catalog)
    return recommend_similar(movie_id, catalog, limit=limit, text_index=_text_index)

def movie_to_direct(movie):
    return{
        "id": movie.id,
        "genres": [genre.name for genre in movie.genres.all()],
        "directors": [director.name for director in movie.directors.all()],
        "description": movie.description,
        "external_rating": movie.external_rating,
        "external_vote_count": movie.external_vote_count,
    }

