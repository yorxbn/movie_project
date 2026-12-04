import math
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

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

        for genre in target_genres:
            if genre in candidate_genres:
                score += genre_weight

        for director in target_directors:
            if director in candidate["directors"]:
                score += director_weight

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