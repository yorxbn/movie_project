import numpy as np


def split_ratings(ratings, catalog_ids, known_share=0.8):
    """Разделяем отсортированную по времени историю каждого пользователя."""
    known_by_user = {}
    hidden_by_user = {}

    for user_id, rows in ratings.items():
        rows = [row for row in rows if row[1] in catalog_ids]
        split_index = int(len(rows) * known_share)
        known_by_user[user_id] = rows[:split_index]
        hidden_by_user[user_id] = rows[split_index:]

    return known_by_user, hidden_by_user


def train_model(
    known_by_user,
    factor_count=20,
    epoch_count=10,
    learning_rate=0.01,
    regularization=0.02,
    seed=42,
    verbose=False,
):
    """Обучаем векторы пользователей и фильмов градиентным спуском."""
    training_ratings = [
        (user_id, movie_id, rating)
        for user_id, rows in known_by_user.items()
        for timestamp, movie_id, rating in rows
    ]
    if not training_ratings:
        raise ValueError("Для обучения нужны известные оценки.")

    # Индексы
    user_ids = sorted({user_id for user_id, _, _ in training_ratings})
    movie_ids = sorted({movie_id for _, movie_id, _ in training_ratings})
    user_to_index = {user_id: index for index, user_id in enumerate(user_ids)}
    movie_to_index = {movie_id: index for index, movie_id in enumerate(movie_ids)}

    # Начальные векторы
    random = np.random.default_rng(seed)
    user_factors = random.normal(0, 0.1, size=(len(user_ids), factor_count))
    movie_factors = random.normal(0, 0.1, size=(len(movie_ids), factor_count))
    # Средняя оценка
    global_mean = float(np.mean([rating for _, _, rating in training_ratings]))
    rmse_history = []

    # Обучение
    for epoch in range(epoch_count):
        random.shuffle(training_ratings)

        for user_id, movie_id, actual_rating in training_ratings:
            user_index = user_to_index[user_id]
            movie_index = movie_to_index[movie_id]
            user_vector = user_factors[user_index]
            movie_vector = movie_factors[movie_index]

            # Прогноз и ошибка
            prediction = global_mean + user_vector @ movie_vector
            error = actual_rating - prediction
            # Исходные векторы
            old_user_vector = user_vector.copy()
            old_movie_vector = movie_vector.copy()

            # Обновление векторов
            user_factors[user_index] += learning_rate * (
                error * old_movie_vector - regularization * old_user_vector
            )
            movie_factors[movie_index] += learning_rate * (
                error * old_user_vector - regularization * old_movie_vector
            )

        # RMSE на обучении
        squared_error_sum = 0.0
        for user_id, movie_id, actual_rating in training_ratings:
            prediction = global_mean + (
                user_factors[user_to_index[user_id]]
                @ movie_factors[movie_to_index[movie_id]]
            )
            squared_error_sum += (actual_rating - prediction) ** 2

        training_rmse = float(np.sqrt(squared_error_sum / len(training_ratings)))
        rmse_history.append(training_rmse)
        if verbose:
            print(f"Эпоха {epoch + 1}: RMSE на обучении = {training_rmse:.3f}")

    return {
        "user_to_index": user_to_index,
        "movie_to_index": movie_to_index,
        "user_factors": user_factors,
        "movie_factors": movie_factors,
        "global_mean": global_mean,
        "rmse_history": rmse_history,
    }


def predict_rating(model, user_id, movie_id):
    """Для неизвестного пользователя или фильма возвращаем среднюю оценку."""
    prediction = model["global_mean"]
    user_index = model["user_to_index"].get(user_id)
    movie_index = model["movie_to_index"].get(movie_id)

    if user_index is not None and movie_index is not None:
        prediction += (model["user_factors"][user_index] @ model["movie_factors"][movie_index])
    return float(prediction)


def recommend_from_ratings(model, user_id, movies, rated_ids, limit=10):
    """Выбираем фильмы с наибольшим прогнозом, исключая уже оценённые."""
    if limit <= 0:
        return []
    candidates = [
        (movie["id"], predict_rating(model, user_id, movie["id"]))
        for movie in movies
        if movie["id"] not in rated_ids
    ]
    candidates.sort(key=lambda item: (-item[1], item[0]))
    return [movie_id for movie_id, prediction in candidates[:limit]]


if __name__ == "__main__":
    from apps.recommendations.evaluation import load_movies, load_ratings

    movies = load_movies()
    known_by_user, hidden_by_user = split_ratings(
        load_ratings(), {movie["id"] for movie in movies},
    )
    model = train_model(known_by_user, verbose=True)

    # RMSE на скрытых оценках
    test_squared_error_sum = 0.0
    baseline_squared_error_sum = 0.0
    test_count = 0

    for user_id, rows in hidden_by_user.items():
        for timestamp, movie_id, actual_rating in rows:
            prediction = predict_rating(model, user_id, movie_id)
            test_squared_error_sum += (actual_rating - prediction) ** 2
            baseline_squared_error_sum += (actual_rating - model["global_mean"]) ** 2
            test_count += 1

    if test_count:
        test_rmse = np.sqrt(test_squared_error_sum / test_count)
        baseline_rmse = np.sqrt(baseline_squared_error_sum / test_count)
        print(f"RMSE на скрытых оценках: {test_rmse:.3f}")
        print(f"RMSE прогноза средней оценкой: {baseline_rmse:.3f}")

    # Попадания
    checked_users = 0
    users_with_hits = 0
    for user_id, rows in hidden_by_user.items():
        hidden_liked_ids = {movie_id for _, movie_id, rating in rows if rating >= 4}
        if not hidden_liked_ids:
            continue
        rated_ids = {movie_id for _, movie_id, _ in known_by_user[user_id]}
        recommendations = recommend_from_ratings(model, user_id, movies, rated_ids)
        checked_users += 1
        if set(recommendations) & hidden_liked_ids:
            users_with_hits += 1

    print("Пользователей для проверки:", checked_users)
    print("Пользователей с попаданием:", users_with_hits)
    if checked_users:
        print(f"Hit Rate@10 новой модели: {users_with_hits / checked_users:.2%}")
