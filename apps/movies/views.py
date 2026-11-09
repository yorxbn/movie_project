from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from .models import Movie
def movie_list(request):
    query= request.GET.get("q", "").strip()
    movies = Movie.objects.order_by("title", "id")
    if query:
        movies = movies.filter(title__icontains=query)
    page = Paginator(movies.values("id", "title", "year"),20).get_page(request.GET.get("page",1))
    return JsonResponse({
        "movies":list(page.object_list),
        "page": page.number,
        "total_pages": page.paginator.num_pages,
    })
def movie_detail(request, movie_id):
    movie = get_object_or_404(Movie, id = movie_id)
    return JsonResponse({
        "id":movie.id,
        "title":movie.title,
        "year":movie.year,
        "description":movie.description,
        "poster_path":movie.poster_path,
        "external_rating":movie.external_rating,
        "genres":list(movie.genres.values_list("name", flat = True)),
        "directors":list(movie.directors.values_list("name", flat = True)),
    })