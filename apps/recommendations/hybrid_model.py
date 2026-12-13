from collections import Counter

from .model import build_text_index, recommend_for_user
from .ratings_model import recommend_from_ratings, split_ratings, train_model


def combine_recommendations(content_ids, rating_ids, limit=10, content_weight=0.5):
    """Суммируем взвешенные обратные позиции в двух списках."""
    if not 0 <= content_weight <= 1:
        raise ValueError("Вес прежнего алгоритма должен быть от 0 до 1.")
    if limit <= 0:
        return []

    scores = {}
    for recommendations, weight in (
        (content_ids, content_weight),
        (rating_ids, 1 - content_weight),
    ):
        if weight == 0:
            continue
        for place, movie_id in enumerate(dict.fromkeys(recommendations), start=1):
            scores[movie_id] = scores.get(movie_id, 0) + weight / place

    ranked_ids = sorted(scores, key=lambda movie_id: (-scores[movie_id], movie_id))
    return ranked_ids[:limit]


def compare_recommendations(
    movies, known_by_user, hidden_by_user, model, content_weights, limit=10,
):
    # Все методы используют известные оценки всех пользователей.
    community_counts = Counter(
        movie_id
        for rows in known_by_user.values()
        for _, movie_id, rating in rows
        if rating >= 4
    )
    text_index = build_text_index(movies)
    hits_by_weight = {weight: 0 for weight in content_weights}
    checked_users = 0

    for user_id, hidden_rows in hidden_by_user.items():
        hidden_liked = {movie_id for _, movie_id, rating in hidden_rows if rating >= 4}
        if not hidden_liked:
            continue

        known_rows = known_by_user[user_id]
        rated_ids = {movie_id for _, movie_id, _ in known_rows}
        liked_ids = [movie_id for _, movie_id, rating in known_rows if rating >= 4][-20:]

        # В объединение передаём по 100 кандидатов, итоговый список — десять.
        content_ids = recommend_for_user(
            liked_ids, rated_ids, movies, limit=100,
            community_counts=community_counts, text_index=text_index,
        )
        rating_ids = recommend_from_ratings(
            model, user_id, movies, rated_ids, limit=100,
        )

        for weight in content_weights:
            recommendations = combine_recommendations(
                content_ids, rating_ids, limit=limit, content_weight=weight,
            )
            if set(recommendations) & hidden_liked:
                hits_by_weight[weight] += 1
        checked_users += 1

    if not checked_users:
        raise ValueError("Для проверки нужны скрытые положительные оценки.")
    return hits_by_weight, checked_users


if __name__ == "__main__":
    from .evaluation import load_movies, load_ratings

    movies = load_movies()
    catalog_ids = {movie["id"] for movie in movies}
    known_by_user, test_by_user = split_ratings(load_ratings(), catalog_ids)

    # Из известных 80% отделяем последние 20% для выбора веса.
    # Таким образом, по времени получаем примерно 64% / 16% / 20%.
    train_by_user, validation_by_user = split_ratings(known_by_user, catalog_ids)
    weights = (0.25, 0.5, 0.75)

    print("Валидация: обучаем модель только на ранней части известных оценок.", flush=True)
    validation_model = train_model(train_by_user)
    validation_hits, validation_users = compare_recommendations(
        movies, train_by_user, validation_by_user, validation_model, weights,
    )
    for weight in weights:
        print(
            f"Вес прежнего алгоритма {weight:.2f}: "
            f"{validation_hits[weight]}/{validation_users} = "
            f"{validation_hits[weight] / validation_users:.2%}",
            flush=True,
        )

    # При равенстве результатов предпочитаем больший вклад прежнего алгоритма.
    selected_weight = max(weights, key=lambda weight: (validation_hits[weight], weight))
    print(f"По валидации выбран вес {selected_weight:.2f}.", flush=True)

    final_model = train_model(known_by_user)
    test_hits, test_users = compare_recommendations(
        movies, known_by_user, test_by_user, final_model,
        (1.0, 0.0, selected_weight),
    )
    for title, weight in (
        ("Прежний алгоритм", 1.0),
        ("Матричная факторизация", 0.0),
        ("Гибрид", selected_weight),
    ):
        print(
            f"{title}: {test_hits[weight]}/{test_users} = "
            f"{test_hits[weight] / test_users:.2%}",
            flush=True,
        )
