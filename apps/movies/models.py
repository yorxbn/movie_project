from django.db import models
class Genre(models.Model):
    tmdb_id = models.PositiveIntegerField(unique=True)
    name = models.CharField(max_length = 255)
    def __str__(self):
        return self.name
class Director(models.Model):
    tmdb_id = models.PositiveIntegerField(unique = True)
    name = models.CharField(max_length = 255)
    def __str__(self):
        return self.name

class Movie(models.Model):
    source = models.CharField(max_length = 50)
    external_id = models.CharField(max_length = 100)
    title = models.CharField(max_length=255)
    genres = models.ManyToManyField(Genre, related_name = "movies", blank = True)
    directors = models.ManyToManyField(Director, related_name = "movies", blank = True)
    year = models.PositiveSmallIntegerField(null = True, blank = True)
    description = models.TextField(blank = True)
    poster_path = models.CharField(max_length = 255, blank = True)
    external_rating = models.FloatField(null = True, blank = True)
    external_vote_count = models.PositiveIntegerField(null = True, blank = True)
    @property
    def poster_url(self):
        if self.poster_path =="":
            return ""
        else:
            return f"https://image.tmdb.org/t/p/w500{self.poster_path}"
    def __str__(self):
        return self.title
    class Meta:
        constraints=[
            models.UniqueConstraint(
                fields = ["source", "external_id"],
                name = "unique_movie_source_id",
            )
        ]