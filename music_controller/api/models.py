from django.db import models
from django.conf import settings
import string
import random


def generate_unique_code():
    length = 6

    while True:
        code = ''.join(
            random.choices(string.ascii_uppercase, k=length)
        )

        if not Room.objects.filter(code=code).exists():
            break

    return code


class Room(models.Model):

    code = models.CharField(
        max_length=8,
        default=generate_unique_code,
        unique=True
    )

    host = models.CharField(
        max_length=50,
        unique=True
    )

    gust_can_pause = models.BooleanField(
        default=False
    )

    votes_to_skip = models.IntegerField(
        default=1
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    image = models.ImageField(
        upload_to='room_images/',
        null=True,
        blank=True
    )

    def __str__(self):
        return self.code


class Registration(models.Model):

    name = models.CharField(max_length=100)
    phone = models.CharField(   unique=True, max_length=15)
    email = models.EmailField(unique=True)
    photo = models.ImageField( upload_to='registration_photos/',null=True, blank=True)
    password = models.CharField(  max_length=128 )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class NewsNews(models.Model):
    News = models.TextField(max_length=100)
    Details = models.TextField(max_length=500)
    Source = models.CharField(
        max_length=50,
        default='http://127.0.0.1:8000/News'
    )


class MediaItem(models.Model):
    class Category(models.TextChoices):
        MOVIE = "movie", "Movie"
        SERIES = "series", "Series"
        ANIME = "anime", "Anime"

    imdb_id = models.CharField(max_length=16)
    category = models.CharField(max_length=10, choices=Category.choices)
    top_rank = models.PositiveSmallIntegerField(null=True, blank=True)
    omdb_type = models.CharField(max_length=10)
    title = models.CharField(max_length=255)
    year = models.CharField(max_length=24, blank=True)
    genre = models.CharField(max_length=255, blank=True)
    length = models.CharField(max_length=64, blank=True)
    poster_url = models.URLField(max_length=500, blank=True)
    synopsis = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="catalog_additions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["imdb_id", "category"],
                name="unique_imdb_title_per_category",
            ),
        ]

    def __str__(self):
        return self.title


class MediaFavorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="media_favorites",
    )
    item = models.ForeignKey(
        MediaItem,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item"],
                name="unique_user_media_favorite",
            ),
        ]


class MediaRating(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="media_ratings",
    )
    item = models.ForeignKey(
        MediaItem,
        on_delete=models.CASCADE,
        related_name="ratings",
    )
    rating = models.PositiveSmallIntegerField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item"],
                name="unique_user_media_rating",
            ),
            models.CheckConstraint(
                condition=models.Q(rating__gte=1, rating__lte=10),
                name="media_rating_between_1_and_10",
            ),
        ]
