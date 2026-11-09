from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
class Rating(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name = "ratings",
    )
    movie = models.ForeignKey(
        "movies.Movie",
        on_delete=models.CASCADE,
        related_name = "user_ratings",
    )
    value = models.PositiveSmallIntegerField(
        validators = [MinValueValidator(1), MaxValueValidator(5)]
    )
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now= True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields = ["user", "movie"],
                name = "UNIQUE_USER_MOVIE_RATING",
            ),
            models.CheckConstraint(
                condition = models.Q(value__gte=1,value__lte=5),
                name="rating_value_1_5",
            ),
        ]
