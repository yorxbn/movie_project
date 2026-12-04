from .model import recommend_similar

def get_recommendations(movie_id, movies, limit = 3):
    catalog = [movie_to_direct(movie) for movie in movies]
    return recommend_similar(movie_id, catalog, limit=limit)

def movie_to_direct(movie):
    return{
        "id": movie.id,
        "genres": [genre.name for genre in movie.genres.all()],
        "directors": [director.name for director in movie.directors.all()],
        "description": movie.description,
        "external_rating": movie.external_rating,
        "external_vote_count": movie.external_vote_count,
    }

