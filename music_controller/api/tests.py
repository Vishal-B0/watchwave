import json
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from api.management.commands import import_top_catalog
from api.models import MediaFavorite, MediaItem, MediaRating


class CatalogAPITests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="viewer",
            email="viewer@example.com",
            password="SecurePassword!2026",
        )
        self.item = MediaItem.objects.create(
            imdb_id="tt1234567",
            category=MediaItem.Category.MOVIE,
            omdb_type="movie",
            title="Sample Film",
            year="2024",
            genre="Drama",
            length="120 min",
        )

    @override_settings(OMDB_API_KEY="")
    def test_omdb_search_requires_an_api_key(self):
        response = self.client.get("/api/catalog/search/?q=sample&category=movie")

        self.assertEqual(response.status_code, 503)
        self.assertIn("OMDB_API_KEY", response.json()["error"])

    @override_settings(OMDB_API_KEY="test-key")
    @patch("api.catalog_views._omdb_request")
    def test_search_marks_titles_already_in_the_shared_catalog(self, omdb_request):
        omdb_request.return_value = {
            "Search": [
                {
                    "imdbID": "tt1234567",
                    "Title": "Sample Film",
                    "Year": "2024",
                    "Poster": "N/A",
                    "Type": "movie",
                },
            ],
        }

        response = self.client.get("/api/catalog/search/?q=sample&category=movie")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["results"][0]["already_added"])

    @patch("api.catalog_views._omdb_request")
    def test_same_imdb_title_cannot_be_added_twice(self, omdb_request):
        self.client.force_login(self.user)
        omdb_request.return_value = {
            "imdbID": "tt1234567",
            "Title": "Sample Film",
            "Type": "movie",
            "Genre": "Drama",
        }

        response = self.client.post(
            "/api/catalog/add/",
            data=json.dumps({
                "imdb_id": "tt1234567",
                "category": "movie",
                "rating": 8,
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(MediaItem.objects.filter(imdb_id="tt1234567").count(), 1)
        omdb_request.assert_not_called()

    def test_catalog_lists_curated_titles_by_rank(self):
        MediaItem.objects.create(
            imdb_id="tt7654321",
            category=MediaItem.Category.MOVIE,
            omdb_type="movie",
            title="Ranked Film",
            top_rank=1,
        )

        response = self.client.get("/api/catalog/movie/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"][0]["title"], "Ranked Film")
        self.assertEqual(response.json()["items"][0]["top_rank"], 1)

    def test_catalog_ratings_take_priority_over_curated_rank(self):
        highly_rated = MediaItem.objects.create(
            imdb_id="tt7654321",
            category=MediaItem.Category.MOVIE,
            omdb_type="movie",
            title="Highly Rated Film",
            top_rank=50,
        )
        lower_rated = MediaItem.objects.create(
            imdb_id="tt2345678",
            category=MediaItem.Category.MOVIE,
            omdb_type="movie",
            title="Lower Rated Film",
            top_rank=1,
        )
        MediaRating.objects.create(user=self.user, item=highly_rated, rating=10)
        MediaRating.objects.create(user=self.user, item=lower_rated, rating=8)

        response = self.client.get("/api/catalog/movie/")

        self.assertEqual(
            [item["title"] for item in response.json()["items"][:2]],
            ["Highly Rated Film", "Lower Rated Film"],
        )

    @patch("api.management.commands.import_top_catalog._title_details")
    def test_top_catalog_import_keeps_duplicate_title_in_two_categories(self, title_details):
        ids_by_title = {}

        def fake_title_details(title, year, category):
            ids_by_title.setdefault(title, f"tt{9000000 + len(ids_by_title)}")
            anime_movie_titles = {"Your Name", "A Silent Voice", "Spirited Away", "Princess Mononoke"}
            is_movie = category == MediaItem.Category.MOVIE or (
                category == MediaItem.Category.ANIME and title in anime_movie_titles
            )
            return {
                "imdbID": ids_by_title[title],
                "Type": "movie" if is_movie else "series",
                "Title": title,
                "Year": year,
                "Genre": "Action, Drama",
            }

        title_details.side_effect = fake_title_details
        call_command("import_top_catalog", stdout=StringIO())

        self.assertEqual(
            MediaItem.objects.count(),
            151,
        )
        self.assertEqual(
            MediaItem.objects.get(
                title="Your Name",
                category=MediaItem.Category.ANIME,
            ).top_rank,
            43,
        )

    @override_settings(OMDB_API_KEY="test-key")
    @patch("api.catalog_views._omdb_request")
    def test_signed_in_user_can_add_an_omdb_title(self, omdb_request):
        self.client.force_login(self.user)
        omdb_request.return_value = {
            "imdbID": "tt7654321",
            "Title": "New Film",
            "Year": "2025",
            "Type": "movie",
            "Genre": "Drama",
            "Runtime": "110 min",
            "Poster": "https://example.test/new-film.jpg",
            "Plot": "A new story.",
        }

        response = self.client.post(
            "/api/catalog/add/",
            data=json.dumps({
                "imdb_id": "tt7654321",
                "category": "movie",
                "rating": 8,
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["item"]["length"], "110 min")
        self.assertEqual(response.json()["item"]["my_rating"], 8)
        self.assertEqual(response.json()["item"]["community_rating"], 8)
        self.assertEqual(
            MediaRating.objects.get(item__imdb_id="tt7654321").rating,
            8,
        )
        self.assertEqual(MediaItem.objects.get(imdb_id="tt7654321").created_by, self.user)

    @patch("api.catalog_views._omdb_request")
    def test_adding_catalog_item_requires_valid_rating(self, omdb_request):
        self.client.force_login(self.user)
        response = self.client.post(
            "/api/catalog/add/",
            data=json.dumps({"imdb_id": "tt7654321", "category": "movie"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        omdb_request.assert_not_called()

    def test_only_admins_can_delete_catalog_items(self):
        delete_url = f"/api/catalog/item/{self.item.id}/"

        self.assertEqual(self.client.delete(delete_url).status_code, 401)

        self.client.force_login(self.user)
        self.assertEqual(self.client.delete(delete_url).status_code, 403)
        self.assertTrue(MediaItem.objects.filter(pk=self.item.id).exists())

        admin = get_user_model().objects.create_superuser(
            username="catalog_admin",
            email="admin@example.com",
            password="SecureAdminPassword!2026",
        )
        self.client.force_login(admin)
        response = self.client.delete(delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(MediaItem.objects.filter(pk=self.item.id).exists())

    def test_favorite_is_unique_per_user_and_title(self):
        self.client.force_login(self.user)
        url = f"/api/favorites/{self.item.id}/"

        self.assertEqual(self.client.post(url).status_code, 201)
        self.assertEqual(self.client.post(url).status_code, 200)
        self.assertEqual(MediaFavorite.objects.filter(user=self.user, item=self.item).count(), 1)

    def test_community_rating_averages_distinct_user_ratings(self):
        other_user = get_user_model().objects.create_user(
            username="another_viewer",
            password="SecurePassword!2026",
        )
        MediaRating.objects.create(user=other_user, item=self.item, rating=8)
        self.client.force_login(self.user)

        response = self.client.post(
            f"/api/catalog/item/{self.item.id}/rating/",
            data=json.dumps({"rating": 6}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["community_rating"], 7.0)
        self.assertEqual(response.json()["rating_count"], 2)
        updated_response = self.client.post(
            f"/api/catalog/item/{self.item.id}/rating/",
            data=json.dumps({"rating": 10}),
            content_type="application/json",
        )
        self.assertEqual(updated_response.json()["community_rating"], 9.0)
        self.assertEqual(updated_response.json()["rating_count"], 2)
        self.assertEqual(MediaRating.objects.filter(item=self.item, user=self.user).count(), 1)

    def test_registration_creates_a_logged_in_django_user(self):
        response = self.client.post(
            "/api/auth/register/",
            data=json.dumps({
                "username": "new_viewer",
                "email": "new@example.com",
                "password": "AnotherSecure!2026",
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["user"]["username"], "new_viewer")
        self.assertEqual(self.client.get("/api/auth/me/").json()["user"]["username"], "new_viewer")

    def test_authentication_post_requires_a_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_response = csrf_client.get("/api/csrf/")
        post_data = {
            "identifier": "viewer",
            "password": "SecurePassword!2026",
        }
        rejected_response = csrf_client.post(
            "/api/auth/login/",
            data=json.dumps(post_data),
            content_type="application/json",
        )
        self.assertEqual(rejected_response.status_code, 403)

        response = csrf_client.post(
            "/api/auth/login/",
            data=json.dumps(post_data),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_response.json()["csrfToken"],
        )

        self.assertEqual(response.status_code, 200)

    def test_catalog_requires_authentication_for_favorites(self):
        response = self.client.post(f"/api/favorites/{self.item.id}/")

        self.assertEqual(response.status_code, 401)
