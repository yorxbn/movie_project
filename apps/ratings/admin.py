from django.contrib import admin
from .models import Rating
@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ["user", "movie", "value", "updated_at"]
    search_fields = ["user__username", "movie__title"]
    ordering = ["-updated_at"]