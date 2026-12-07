from django.test import SimpleTestCase
from django.test import Client
class RatingAccessTests(SimpleTestCase):
    def test_guest_redirect_to_login(self):
        response = self.client.post("/movies/1/rate/", {"value":4})
        self.assertEqual(response.status_code,302)
        self.assertEqual(
        response.headers["Location"],
        "/accounts/login/?next=/movies/1/",
        )
    def test_rating_requires_csrf(self):
        client = Client(enforce_csrf_checks = True)
        response = client.post("/movies/1/rate/", {"value":4})
        self.assertEqual(response.status_code,403)
    def test_rating_rejects_get(self):
        response = self.client.get("/movies/1/rate/")
        self.assertEqual(response.status_code,405)