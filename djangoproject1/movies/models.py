from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

class Genre(models.Model):
    name = models.CharField(max_length=100, verbose_name="Genre")

    def __str__(self):
        return self.name

class Movie(models.Model):
    title = models.CharField(max_length=200, verbose_name="Title")
    year = models.IntegerField(verbose_name="Year")
    description = models.TextField(verbose_name="Description")
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE, verbose_name="Genre")

    def __str__(self):
        return self.title


class WatchlistEntry(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='watchlist_entries')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='watchlist_entries')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=('user', 'movie'), name='unique_watchlist_user_movie'),
        ]

    def __str__(self):
        return f'{self.user} wants to watch {self.movie}'


class MovieRating(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='movie_ratings')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='ratings')
    score = models.PositiveSmallIntegerField(
        choices=[(score, str(score)) for score in range(1, 11)],
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=('user', 'movie'), name='unique_user_movie_rating'),
            models.CheckConstraint(
                condition=models.Q(score__gte=1, score__lte=10),
                name='movie_rating_score_between_1_10',
            ),
        ]

    def __str__(self):
        return f'{self.movie}: {self.score}/10 by {self.user}'