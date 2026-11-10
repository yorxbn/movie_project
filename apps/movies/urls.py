from django.urls import path
from .views import movie_list, movie_detail
from apps.ratings.views import rate_movie
urlpatterns = [
    path("", movie_list, name = "movie_list"),
    path("<int:movie_id>/", movie_detail, name="movie_detail"),
    path("<int:movie_id>/rate/", rate_movie, name ="rate_movie"),
    ]
    