"""Сравнение наших рекомендаций с готовыми моделями Surprise на одном разбиении."""

import argparse
import hashlib
import json
import math
import os
import platform
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .evaluation import DATA_DIR, load_movies, load_ratings
from .hybrid_model import compare_recommendations
from .ratings_model import predict_rating, split_ratings, train_model


def evaluate_predictions(predict, movies, known_by_user, hidden_by_user):
    """RMSE по всем скрытым оценкам; HR@10 по пользователям со скрытой оценкой >= 4."""
    squared_error_sum = 0.0
    test_count = 0
    for user_id, rows in hidden_by_user.items():
        for _, movie_id, actual_rating in rows:
            squared_error_sum += (actual_rating - predict(user_id, movie_id)) ** 2
            test_count += 1
    if not test_count:
        raise ValueError("Для сравнения нужны скрытые оценки.")

    hits = 0
    checked_users = 0
    for user_id, rows in hidden_by_user.items():
        hidden_liked = {movie_id for _, movie_id, rating in rows if rating >= 4}
        if not hidden_liked:
            continue
        rated_ids = {movie_id for _, movie_id, _ in known_by_user[user_id]}
        candidates = [
            (movie["id"], predict(user_id, movie["id"]))
            for movie in movies
            if movie["id"] not in rated_ids
        ]
        candidates.sort(key=lambda item: (-item[1], item[0]))
        recommended_ids = {movie_id for movie_id, _ in candidates[:10]}
        hits += bool(recommended_ids & hidden_liked)
        checked_users += 1
        if checked_users % 100 == 0:
            print(f"  Проверено пользователей: {checked_users}", flush=True)
    if not checked_users:
        raise ValueError("Для HR@10 нужны скрытые положительные оценки.")

    return {
        "rmse": math.sqrt(squared_error_sum / test_count),
        "test_ratings": test_count,
        "hits": hits,
        "users": checked_users,
        "hit_rate_at_10": hits / checked_users,
    }


def print_result(name, result):
    rmse = result["rmse"]
    rmse_text = f"{rmse:.6f}" if rmse is not None else "не применимо"
    print(
        f"{name}: RMSE={rmse_text}; HR@10="
        f"{result['hits']}/{result['users']} = {result['hit_rate_at_10']:.2%}",
        flush=True,
    )


def run_benchmark(output_path):
    movies = load_movies()
    known_by_user, hidden_by_user = split_ratings(
        load_ratings(), {movie["id"] for movie in movies},
    )
    train_count = sum(map(len, known_by_user.values()))
    test_count = sum(map(len, hidden_by_user.values()))
    print(f"Каталог: {len(movies)}; обучение: {train_count}; проверка: {test_count}.", flush=True)
    results = {}

    print("Обучаем нашу матричную факторизацию.", flush=True)
    started = perf_counter()
    model = train_model(known_by_user)
    train_seconds = perf_counter() - started
    started = perf_counter()
    result = evaluate_predictions(
        lambda user_id, movie_id: predict_rating(model, user_id, movie_id),
        movies, known_by_user, hidden_by_user,
    )
    result.update(
        train_seconds=train_seconds,
        evaluation_seconds=perf_counter() - started,
        parameters={"factors": 20, "epochs": 10, "learning_rate": 0.01,
                    "regularization": 0.02, "seed": 42, "biases": False},
    )
    results["our_mf"] = result
    print_result("Наша MF", result)

    print("Проверяем прежний алгоритм и гибрид с ранее выбранным весом 0.75.", flush=True)
    started = perf_counter()
    hits_by_weight, users = compare_recommendations(
        movies, known_by_user, hidden_by_user, model, (1.0, 0.75),
    )
    combined_seconds = perf_counter() - started
    for name, weight in (("our_site_algorithm", 1.0), ("our_hybrid", 0.75)):
        result = {
            "rmse": None,
            "hits": hits_by_weight[weight], "users": users,
            "hit_rate_at_10": hits_by_weight[weight] / users,
            "parameters": {"content_weight": weight, "pool_per_method": 100},
        }
        results[name] = result
        print_result(name, result)

    with TemporaryDirectory(prefix="surprise-benchmark-") as temporary_dir:
        os.environ.setdefault("SURPRISE_DATA_FOLDER", temporary_dir)
        from surprise import Dataset, KNNBaseline, Reader, SVD

        training_file = Path(temporary_dir) / "train.tsv"
        with training_file.open("w", encoding="utf-8") as file:
            for user_id, rows in known_by_user.items():
                for _, movie_id, rating in rows:
                    file.write(f"{user_id}\t{movie_id}\t{rating}\n")
        reader = Reader(line_format="user item rating", sep="\t", rating_scale=(0.5, 5))
        trainset = Dataset.load_from_file(str(training_file), reader=reader).build_full_trainset()

        configurations = (
            ("surprise_svd", SVD(random_state=42),
             {"n_factors": 100, "n_epochs": 20, "biased": True,
              "lr_all": 0.005, "reg_all": 0.02, "random_state": 42}),
            ("surprise_knn_baseline", KNNBaseline(
                k=40, sim_options={"name": "pearson_baseline", "user_based": True},
                verbose=False,
             ),
             {"k": 40, "min_k": 1,
              "sim_options": {"name": "pearson_baseline", "user_based": True},
              "bsl_options": {"method": "als", "n_epochs": 10, "reg_u": 15, "reg_i": 10}}),
        )
        for name, algorithm, parameters in configurations:
            print(f"Обучаем {name}.", flush=True)
            started = perf_counter()
            algorithm.fit(trainset)
            train_seconds = perf_counter() - started
            started = perf_counter()
            result = evaluate_predictions(
                lambda user_id, movie_id: algorithm.predict(
                    str(user_id), str(movie_id), clip=False,
                ).est,
                movies, known_by_user, hidden_by_user,
            )
            result.update(
                parameters=parameters, train_seconds=train_seconds,
                evaluation_seconds=perf_counter() - started,
            )
            results[name] = result
            print_result(name, result)

    train_movie_ids = {movie_id for rows in known_by_user.values() for _, movie_id, _ in rows}
    report = {
        "protocol": {
            "split": "Per-user chronological 80% train / 20% test, after catalog filtering",
            "train_ratings": train_count, "test_ratings": test_count,
            "catalog_movies": len(movies), "total_users": len(known_by_user),
            "ranking_users": users, "positive_threshold": 4, "top_k": 10,
            "candidates": "Full catalog excluding all movies rated in train; no sampled negatives",
            "test_ratings_for_unseen_movies": sum(
                movie_id not in train_movie_ids
                for rows in hidden_by_user.values() for _, movie_id, _ in rows
            ),
            "prediction_clipping": False,
            "tie_breaker": "Ascending integer TMDB movie ID",
            "hybrid_weight": "0.75 content / 0.25 MF, selected in the previous validation experiment",
            "limitations": "One split and seed; test previously inspected; no significance claim or test-based tuning",
        },
        "environment": {
            "python": platform.python_version(),
            **{name: version(name) for name in ("numpy", "scikit-learn", "scikit-surprise", "scipy")},
        },
        "data_sha256": {
            filename: hashlib.sha256((DATA_DIR / filename).read_bytes()).hexdigest()
            for filename in ("movies_metadata.csv", "credits.csv", "links_small.csv", "ratings_small.csv")
        },
        "content_and_hybrid_evaluation_seconds": combined_seconds,
        "results": results,
    }
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Результаты сохранены: {output_path.resolve()}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("benchmark_results.json"))
    run_benchmark(parser.parse_args().output)
