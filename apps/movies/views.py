from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.shortcuts import render
from apps.ratings.forms import RatingForm
from .models import Movie
from apps.ratings.models import Rating
from django.contrib.auth.decorators import login_required
from apps.recommendations.services import get_recommendations, get_user_recommendations  #ML (garnacho)

def movie_list(request):
    query= request.GET.get("q", "").strip()
    movies = Movie.objects.order_by("title", "id")
    if query:
        movies = movies.filter(title__icontains=query)
    page = Paginator(movies.values("id", "title", "year"),20).get_page(request.GET.get("page",1))
    return render(
        request,
        "movies/list.html",
        {"page":page , "query":query},
        )
def movie_detail(request, movie_id):
    movie = get_object_or_404(Movie, id = movie_id)
    #ML (garnacho) — подбор похожих фильмов для карточки.
    catalog = Movie.objects.prefetch_related("genres", "directors")
    recommendation_ids = get_recommendations(movie.id, catalog)
    movies_by_id = {movie.id: movie for movie in catalog}
    recommendations = [movies_by_id[mid] for mid in recommendation_ids]
    rating = None
    if request.user.is_authenticated:
        rating = Rating.objects.filter(user=request.user, movie=movie).first()
    form=RatingForm(instance = rating)
    return render(request, "movies/detail.html", {
        "movie": movie,
        "form": form,
        "recommendation": recommendations,  #ML (garnacho)
    })

#ML (garnacho) — персональная подборка «Для тебя».
@login_required
def for_you(request):
    catalog = Movie.objects.prefetch_related("genres", "directors")
    recommendation_ids = get_user_recommendations(request.user, catalog)
    movies_by_id = {movie.id: movie for movie in catalog}
    return render(request, "movies/for_you.html", {
        "recommendations": [movies_by_id[mid] for mid in recommendation_ids],
        "has_liked": request.user.ratings.filter(value__gte=4).exists(),
    })
