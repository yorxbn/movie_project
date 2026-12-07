from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from apps.movies.models import Movie
from .forms import RatingForm
from .models import Rating
from django.shortcuts import redirect
from django.contrib.auth.views import redirect_to_login
from django.urls import reverse 
from django.contrib import messages

@require_POST
@csrf_protect
def rate_movie(request,movie_id):
    if not request.user.is_authenticated:
        next_url = reverse("movie_detail", kwargs={"movie_id": movie_id})
        return redirect_to_login(next_url)

    movie = get_object_or_404(Movie, id=movie_id)
    form = RatingForm(request.POST)
    if not (form.is_valid()):
        messages.error(request, "Введите целую оценку от 1 до 5")
        return redirect("movie_detail", movie_id= movie.id)
    rating,created = Rating.objects.update_or_create(
        user = request.user,
        movie = movie,
        defaults ={"value":form.cleaned_data["value"],},
    )
    if created:
        messages.success(request, "Оценка добавлена")
    else:
        messages.success(request, "Оценка изменена")

    return redirect("movie_detail",movie_id= movie.id)

    