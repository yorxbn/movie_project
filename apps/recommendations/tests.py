import unittest

from apps.recommendations.model import recommend_similar

MOVIES = [
    {"id": 42, "description": "astronaut explores a distant planet",
     "genres": ["Drama", "Adventure"], "directors": ["Christopher Nolan"], "external_rating": 8.1},
    {"id": 31, "description": "family survives a storm",
     "genres": ["Drama"], "directors": ["Christopher Nolan"], "external_rating": 8.1},
    {"id": 17, "description": "astronaut survives on a distant planet",
     "genres": ["Adventure", "Drama"], "directors": ["Denis Villeneuve"], "external_rating": 8.5},
    {"id": 8, "description": "detective investigates a murder",
     "genres": ["Crime"], "directors": ["Rian Johnson"], "external_rating": 7.9},
]

# Похожие фильмы
class RecommendSimilarTests(unittest.TestCase):
    def test_source_movie_is_excluded(self):
        result = recommend_similar(42, MOVIES)
        self.assertNotIn(42, result)

    def test_unknown_movie(self):
        result = recommend_similar(999, MOVIES)
        self.assertEqual(result, [])

    def test_not_common_movie(self):
        result = recommend_similar(42, MOVIES)
        self.assertNotIn(8, result)

    def test_limit(self):
        result = recommend_similar(42, MOVIES, limit = 1)
        self.assertEqual(len(result), 1)

    def test_score_sorted_by_rating(self):
        movies = [
            {"id": 1, "genres": ["Comedy"], "directors": [], "external_rating": 7.0},
            {"id": 2, "genres": ["Comedy"], "directors": [], "external_rating": 6.0},
            {"id": 3, "genres": ["Comedy"], "directors": [], "external_rating": 9.0},
        ]
        result = recommend_similar(1, movies)
        self.assertEqual(result, [3,2])

    def test_score_sorted_whithout_rating(self):
        movies = [
            {"id": 1, "description": "astronaut explores planet",
             "genres": ["Drama"], "directors": [], "external_rating": 8.0},
            {"id": 2, "description": "astronaut explores space",
             "genres": ["Drama"], "directors": [], "external_rating": 6.0},
            {"id": 3, "description": "detective solves murder",
             "genres": ["Drama"], "directors": [], "external_rating": 9.0},
        ]
        result = recommend_similar(1, movies)
        self.assertEqual(result, [2, 3])

# Гибрид
class HybridRecommendationTests(unittest.TestCase):
    def test_agreement_of_both_methods_promotes_movie(self):
        from .hybrid_model import combine_recommendations

        self.assertEqual(combine_recommendations([10, 20], [20, 30]), [20, 10, 30])

    def test_weight_endpoints_reproduce_original_lists(self):
        from .hybrid_model import combine_recommendations

        self.assertEqual(
            combine_recommendations([10, 20], [20, 30], content_weight=1),
            [10, 20],
        )
        self.assertEqual(
            combine_recommendations([10, 20], [20, 30], content_weight=0),
            [20, 30],
        )

    def test_duplicates_do_not_add_extra_votes(self):
        from .hybrid_model import combine_recommendations

        self.assertEqual(
            combine_recommendations([10, 10, 20], [20, 30]),
            combine_recommendations([10, 20], [20, 30]),
        )

    def test_empty_ranking_and_limit(self):
        from .hybrid_model import combine_recommendations

        self.assertEqual(combine_recommendations([], [20, 30], limit=1), [20])
        self.assertEqual(combine_recommendations([], []), [])

    # Обучение
    def test_training_uses_only_supplied_ratings(self):
        from .ratings_model import predict_rating, train_model

        model = train_model({1: [(100, 10, 4.0)]}, epoch_count=1)
        self.assertEqual(set(model["movie_to_index"]), {10})
        self.assertEqual(predict_rating(model, 1, 999), 4.0)
        self.assertEqual(predict_rating(model, 999, 10), 4.0)
