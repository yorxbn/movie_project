from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from apps.movies.models import Movie
from .forms import RatingForm
from .models import Rating

@require_POST
@csrf_protect
def rate_movie(request,movie_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Войдите в платформу"}, status = 401)
    movie = get_object_or_404(Movie,id = movie_id)
    form = RatingForm(request.POST)

    if not (form.is_valid()):
        return JsonResponse({"errors":form.errors}, status = 400)
    rating,created = Rating.objects.update_or_create(
        user = request.user,
        movie = movie,
        defaults ={"value":form.cleaned_data["value"],},
    )
    return JsonResponse({
        "movie_id":movie.id,
        "value" :rating.value,
        "created": created,

    })