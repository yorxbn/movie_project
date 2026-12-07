from django.contrib import admin
from .models import Director, Genre, Movie
@admin.register(Movie) 
class MovieAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "year", "external_rating"]
    search_fields = ["title", "external_id"]
    ordering = ["title", "id"]
admin.site.register([Genre, Director])