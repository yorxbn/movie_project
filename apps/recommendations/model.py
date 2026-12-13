import math
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from collections import defaultdict

def build_text_index(movies):
    movie_ids = [movie["id"] for movie in movies]
    descriptions = [movie.get("description") or "" for movie in movies]
    vectorizer = TfidfVectorizer(stop_words="english")
    words_in = vectorizer.build_analyzer()

    if not any(words_in(text) for text in descriptions):
        return movie_ids, None

    vectors = vectorizer.fit_transform(descriptions)
    return movie_ids, vectors


def recommend_similar(
    movie_id,
    movies,
    limit=3,
    genre_weight=1,
    director_weight=1,
    description_weight=1,
    popularity_weight=1,
    text_index=None,
):
    catalog = {movie["id"]: movie for movie in movies}

    if movie_id not in catalog:
        return []

    if text_index is None:
        text_index = build_text_index(movies)
    index_ids, vectors = text_index

    # Сравнение описаний
    similarity_by_id = {}
    if vectors is not None:
        target_index = index_ids.index(movie_id)
        similarities = cosine_similarity(vectors[target_index], vectors)[0]
        similarity_by_id = dict(zip(index_ids, similarities))

    target_genres = catalog[movie_id]["genres"]
    target_directors = catalog[movie_id]["directors"]
    max_votes = max(movie.get("external_vote_count") or 0 for movie in movies)
    matches = []

    for candidate_id, candidate in catalog.items():
        if candidate_id == movie_id:
            continue

        candidate_genres = candidate["genres"]
        score = description_weight * similarity_by_id.get(candidate_id, 0)

        # Жанры
        for genre in target_genres:
            if genre in candidate_genres:
                score += genre_weight

        # режиссёры
        for director in target_directors:
            if director in candidate["directors"]:
                score += director_weight

        # Надбавка за популярность
        if score > 0:
            votes = candidate.get("external_vote_count") or 0
            if max_votes > 0:
                score += popularity_weight * math.log1p(votes) / math.log1p(max_votes)
            rating = candidate.get("external_rating") or 0
            matches.append((candidate_id, score, rating))


    matches.sort(key=lambda match: (-match[1], -match[2], match[0]))

    return [
        candidate_id
        for candidate_id, score, rating in matches[:limit]
    ]

# Популярные
def popular_movies(movies, rated_ids, limit=10):
    candidates = [movie for movie in movies if movie["id"] not in rated_ids]
    candidates.sort(key=lambda movie: (-(movie.get("external_vote_count") or 0), movie["id"]))
    return [movie["id"] for movie in candidates[:limit]]


def recommend_for_user(
    liked_ids, rated_ids, movies, limit=10, per_movie=20,
    community_counts=None, community_weight=2, text_index=None,
):
    if text_index is None:
        text_index = build_text_index(movies)

    # Подборки по любимым фильмам
    points = defaultdict(int)
    for liked_id in liked_ids:
        similar = recommend_similar(liked_id, movies, limit=per_movie, text_index=text_index)
        for place, candidate_id in enumerate(similar):
            if candidate_id in rated_ids:
                continue
            points[candidate_id] += per_movie - place

    if not points:
        return popular_movies(movies, rated_ids, limit)

    # Баллы и популярность у зрителей
    top_points = max(points.values())
    max_count = max(community_counts.values()) if community_counts else 0
    scores = {}
    for movie_id, movie_points in points.items():
        score = movie_points / top_points
        if max_count > 0:
            count = community_counts.get(movie_id, 0)
            score += community_weight * math.log1p(count) / math.log1p(max_count)
        scores[movie_id] = score

    ranked = sorted(scores, key=lambda movie_id: (-scores[movie_id], movie_id))
    return ranked[:limit]


if __name__ == "__main__":
    movies = [
        {
            "id": 42,
            "description": "astronaut explores a distant planet",
            "genres": ["Drama", "Adventure"],
            "directors": ["Christopher Nolan"],
            "external_rating": 8.1,
        },
        {
            "id": 31,
            "description": "family survives a storm",
            "genres": ["Drama"],
            "directors": ["Christopher Nolan"],
            "external_rating": 8.1,
        },
        {
            "id": 17,
            "description": "astronaut survives on a distant planet",
            "genres": ["Adventure", "Drama"],
            "directors": ["Denis Villeneuve"],
            "external_rating": 8.5,
        },
        {
            "id": 8,
            "description": "detective investigates a murder",
            "genres": ["Crime"],
            "directors": ["Rian Johnson"],
            "external_rating": 7.9,
        },
    ]

    recommendations = recommend_similar(42, movies)
    print(recommendations) 
    movies[1]["description"] = movies[0]["description"]
    print(recommend_similar(42, movies))