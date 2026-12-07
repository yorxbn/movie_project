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