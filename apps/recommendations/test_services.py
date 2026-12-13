from unittest.mock import patch

from django.test import SimpleTestCase

from . import services


class TextIndexCacheTests(SimpleTestCase):
    def setUp(self):
        cache_patch = patch.object(services, "_text_index_cache", None)
        cache_patch.start()
        self.addCleanup(cache_patch.stop)

    def test_same_text_reuses_index_when_rating_changes(self):
        catalog = [{"id": 1, "description": "space planet", "external_rating": 5}]
        first = services.get_text_index(catalog)
        catalog[0]["external_rating"] = 9
        self.assertIs(services.get_text_index(catalog), first)

    def test_description_edit_rebuilds_index_at_same_size(self):
        catalog = [{"id": 1, "description": "space planet"}]
        first = services.get_text_index(catalog)
        catalog[0]["description"] = "detective murder"
        updated = services.get_text_index(catalog)
        self.assertIsNot(updated, first)
        self.assertEqual(updated[0], [1])

    def test_replacing_movie_rebuilds_index_at_same_size(self):
        services.get_text_index([{"id": 1, "description": "space planet"}])
        updated = services.get_text_index([{"id": 2, "description": "space planet"}])
        self.assertEqual(updated[0], [2])

    def test_reordering_movies_preserves_alignment(self):
        catalog = [
            {"id": 1, "description": "space planet"},
            {"id": 2, "description": "detective murder"},
        ]
        first = services.get_text_index(catalog)
        updated = services.get_text_index(list(reversed(catalog)))
        self.assertEqual(updated[0], [2, 1])
        self.assertEqual((updated[1] - first[1][::-1]).nnz, 0)

    def test_empty_catalog_and_descriptions(self):
        self.assertEqual(services.get_text_index([]), ([], None))
        self.assertEqual(services.get_text_index([{"id": 1, "description": None}]), ([1], None))
        self.assertEqual(services.get_text_index([{"id": 1, "description": ""}]), ([1], None))

    def test_movie_added_and_removed(self):
        catalog = [{"id": 1, "description": "space planet"}]
        first = services.get_text_index(catalog)
        catalog.append({"id": 2, "description": "detective murder"})
        self.assertEqual(services.get_text_index(catalog)[0], [1, 2])
        catalog.pop()
        updated = services.get_text_index(catalog)
        self.assertEqual(updated[0], [1])
        self.assertIsNot(updated, first)
