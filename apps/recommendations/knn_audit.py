"""Диагностика KNN: проверка данных, независимый подсчёт и чувствительность настроек."""

import argparse
import json
import math
import os
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .benchmark_models import evaluate_predictions
from .evaluation import load_movies, load_ratings
from .ratings_model import predict_rating, split_ratings, train_model


def summarize(scores, movie_ids, user_ids, known, hidden, neighbor_counts=None):
    """Считаем метрики из сохранённых прогнозов, отдельно от исходного оценщика."""
    movie_index = {int(mid): index for index, mid in enumerate(movie_ids)}
    test_predictions = []
    test_actual = []
    eligible = []
    for user_index, user_id in enumerate(user_ids):
        rows = hidden[user_id]
        for _, mid, rating in rows:
            test_predictions.append(scores[user_index, movie_index[mid]])
            test_actual.append(rating)
        liked = {mid for _, mid, rating in rows if rating >= 4}
        if liked:
            eligible.append((user_index, user_id, liked))

    train_counts = Counter(mid for rows in known.values() for _, mid, _ in rows)
    results = {}
    for clipped in (False, True):
        predictions = np.asarray(test_predictions)
        if clipped:
            predictions = np.clip(predictions, 0.5, 5)
        hits = 0
        top_neighbors = Counter()
        top_vote_counts = []
        top_raw_over_5 = 0
        example = None
        for user_index, user_id, liked in eligible:
            rated = {mid for _, mid, _ in known[user_id]}
            positions = np.array([i for i, mid in enumerate(movie_ids) if mid not in rated])
            user_scores = scores[user_index, positions]
            if clipped:
                user_scores = np.clip(user_scores, 0.5, 5)
            order = np.lexsort((movie_ids[positions], -user_scores))[:10]
            top = positions[order]
            hits += bool(set(movie_ids[top]) & liked)
            top_vote_counts.extend(train_counts[int(movie_ids[i])] for i in top)
            top_raw_over_5 += int(np.count_nonzero(scores[user_index, top] > 5))
            if neighbor_counts is not None:
                top_neighbors.update(map(int, neighbor_counts[user_index, top]))
            if user_id == 2:
                example = [
                    {"movie_id": int(movie_ids[i]), "raw_prediction": float(scores[user_index, i]),
                     "train_rating_count": train_counts[int(movie_ids[i])],
                     "actual_neighbors": int(neighbor_counts[user_index, i]) if neighbor_counts is not None else None}
                    for i in top
                ]
        results["clipped" if clipped else "raw"] = {
            "rmse": float(np.sqrt(np.mean((np.asarray(test_actual) - predictions) ** 2))),
            "test_ratings": len(test_actual), "hits": hits, "users": len(eligible),
            "hit_rate_at_10": hits / len(eligible),
            "top_10_total_slots": len(top_vote_counts),
            "top_10_raw_predictions_over_5": top_raw_over_5,
            "mean_train_ratings_per_top_10_movie": float(np.mean(top_vote_counts)),
            "top_10_actual_neighbor_counts": dict(sorted(top_neighbors.items())),
            "user_2_example": example,
        }
    return results


def run_audit(output_path):
    movies = sorted(load_movies(), key=lambda movie: movie["id"])
    movie_ids = np.array([movie["id"] for movie in movies])
    known, hidden = split_ratings(load_ratings(), set(movie_ids))
    user_ids = sorted(known)
    movie_index = {int(mid): i for i, mid in enumerate(movie_ids)}
    user_index = {uid: i for i, uid in enumerate(user_ids)}
    pairs_known_and_hidden = sum(
        len({mid for _, mid, _ in known[uid]} & {mid for _, mid, _ in hidden[uid]})
        for uid in user_ids
    )
    report = {"protocol": {
        "purpose": "Diagnostic sensitivity check, not parameter selection or an independent new test",
        "train_ratings": sum(map(len, known.values())),
        "test_ratings": sum(map(len, hidden.values())),
        "catalog_movies": len(movies),
        "known_hidden_user_movie_overlap": pairs_known_and_hidden,
        "candidates": "Full catalog minus movies rated in train; ties resolved by ascending TMDB ID",
    }, "results": {}}

    print("Проверяем нашу MF с одинаковыми правилами обрезания.", flush=True)
    model = train_model(known)
    scores = np.array([[predict_rating(model, uid, int(mid)) for mid in movie_ids] for uid in user_ids])
    report["results"]["our_mf"] = summarize(scores, movie_ids, user_ids, known, hidden)

    with TemporaryDirectory(prefix="knn-audit-") as temporary_dir:
        os.environ.setdefault("SURPRISE_DATA_FOLDER", temporary_dir)
        from surprise import Dataset, KNNBaseline, Reader, SVD, accuracy

        path = Path(temporary_dir) / "train.tsv"
        triples = Counter()
        with path.open("w") as file:
            for uid, rows in known.items():
                for _, mid, rating in rows:
                    file.write(f"{uid}\t{mid}\t{rating}\n")
                    triples[(str(uid), str(mid), rating)] += 1
        trainset = Dataset.load_from_file(str(path), Reader(
            line_format="user item rating", sep="\t", rating_scale=(0.5, 5),
        )).build_full_trainset()
        imported = Counter(
            (trainset.to_raw_uid(u), trainset.to_raw_iid(i), r)
            for u, i, r in trainset.all_ratings()
        )
        assert imported == triples, "Изменились ID, оценки или количество обучающих строк"
        report["protocol"]["surprise_training_records_match_exactly"] = True
        report["protocol"]["surprise_known_users"] = trainset.n_users
        report["protocol"]["surprise_known_movies"] = trainset.n_items

        configurations = (
            ("surprise_svd", SVD(random_state=42)),
            ("knn_original_pearson_min1", KNNBaseline(
                k=40, min_k=1, sim_options={"name": "pearson_baseline", "user_based": True}, verbose=False,
            )),
            ("knn_default_msd_min1", KNNBaseline(verbose=False)),
            ("knn_pearson_min5", KNNBaseline(
                k=40, min_k=5, sim_options={"name": "pearson_baseline", "user_based": True}, verbose=False,
            )),
        )
        for name, algorithm in configurations:
            print(f"Проверяем {name}.", flush=True)
            algorithm.fit(trainset)
            scores = np.empty((len(user_ids), len(movie_ids)))
            neighbors = np.zeros_like(scores, dtype=np.int16) if isinstance(algorithm, KNNBaseline) else None
            for u, uid in enumerate(user_ids):
                for i, mid in enumerate(movie_ids):
                    prediction = algorithm.predict(str(uid), str(mid), clip=False)
                    assert prediction.uid == str(uid) and prediction.iid == str(mid)
                    scores[u, i] = prediction.est
                    if neighbors is not None:
                        neighbors[u, i] = prediction.details.get("actual_k", 0)
                if (u + 1) % 100 == 0:
                    print(f"  Пользователей: {u + 1}/{len(user_ids)}", flush=True)
            result = summarize(scores, movie_ids, user_ids, known, hidden, neighbors)
            result["parameters"] = {
                "k": algorithm.k, "min_k": algorithm.min_k,
                "sim_options": dict(algorithm.sim_options),
            } if neighbors is not None else {"n_factors": 100, "n_epochs": 20, "random_state": 42}

            for clipped in (False, True):
                predictions = [
                    algorithm.predict(str(uid), str(mid), r_ui=rating, clip=clipped)
                    for uid, rows in hidden.items() for _, mid, rating in rows
                ]
                library_rmse = accuracy.rmse(predictions, verbose=False)
                assert math.isclose(library_rmse, result["clipped" if clipped else "raw"]["rmse"], rel_tol=1e-12)
            result["rmse_verified_with_surprise_accuracy"] = True
            if name == "knn_original_pearson_min1":
                independent = evaluate_predictions(
                    lambda uid, mid: scores[user_index[uid], movie_index[mid]],
                    movies, known, hidden,
                )
                assert independent["hits"] == result["raw"]["hits"]
                assert independent["users"] == result["raw"]["users"]
                assert independent["hits"] == 4
                result["hit_count_verified_with_original_evaluator"] = True
                for uid in user_ids[:5]:
                    for mid in movie_ids[:100]:
                        expected = algorithm.predict(str(uid), str(mid), clip=True).est
                        actual = np.clip(scores[user_index[uid], movie_index[int(mid)]], 0.5, 5)
                        assert math.isclose(expected, actual, rel_tol=1e-12)
            report["results"][name] = result
            for clipping in ("raw", "clipped"):
                r = result[clipping]
                print(f"{name} / {clipping}: {r['hits']}/{r['users']} = {r['hit_rate_at_10']:.2%}; RMSE={r['rmse']:.6f}", flush=True)

    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"Диагностика сохранена: {output_path}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("knn_audit_results.json"))
    run_audit(parser.parse_args().output)
