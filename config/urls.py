from django.http import JsonResponse
from django.urls import include, path 
from django.contrib import admin
def health_check(request):
    return JsonResponse({"status":"ok"})
urlpatterns = [
    path("health/", health_check),
    path("movies/", include("apps.movies.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("admin/", admin.site.urls),
]