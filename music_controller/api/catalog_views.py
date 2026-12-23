import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import MediaFavorite, MediaItem, MediaRating

OMDB_URL = "https://www.omdbapi.com/"
VALID_CATEGORIES = {choice[0] for choice in MediaItem.Category.choices}
OMDB_API_KEY = getattr(settings, "OMDB_API_KEY", "")

class OMDbError(Exception):
    pass


class OMDbConfigurationError(OMDbError):
    pass


def _read_json(request):
    try:
        return json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _omdb_request(parameters):
    api_key = getattr(settings, "OMDB_API_KEY", OMDB_API_KEY)
    if not api_key:
        raise OMDbConfigurationError(
            "Set OMDB_API_KEY in the environment to enable the catalog."
        )

    query = {"apikey": api_key, "r": "json", **parameters}
    request = Request(
        f"{OMDB_URL}?{urlencode(query)}",
        headers={"User-Agent": "ReelgoodCatalog/1.0"},
    )
    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise OMDbError(f"OMDb returned an error (HTTP {error.code}).") from error
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
        raise OMDbError("OMDb could not be reached. Please try again.") from error

    if not isinstance(data, dict):
        raise OMDbError("OMDb returned an invalid response.")
    if data.get("Response") == "False":
        if data.get("Error") == "Movie not found!":
            return {}
        raise OMDbError(data.get("Error", "OMDb request failed."))
    return data


def _catalog_item_data(item, user=None, favorite_ids=None, rating_by_item=None):
    average = item.community_rating
    favorite_ids = favorite_ids or set()
    rating_by_item = rating_by_item or {}
    return {
        "id": item.id,
        "imdb_id": item.imdb_id,
        "title": item.title,
        "category": item.category,
        "top_rank": item.top_rank,
        "year": item.year,
        "genre": item.genre or "Uncategorized",
        "length": item.length or ("Feature film" if item.omdb_type == "movie" else "Series"),
        "poster": item.poster_url or None,
        "synopsis": item.synopsis or "No synopsis is available for this title yet.",
        "community_rating": round(average, 1) if average is not None else None,
        "rating_count": item.rating_count,
        "my_rating": rating_by_item.get(item.id),
        "is_favorite": item.id in favorite_ids if user and user.is_authenticated else False,
    }


def _annotated_items():
    return MediaItem.objects.annotate(
        community_rating=Avg("ratings__rating"),
        rating_count=Count("ratings__id"),
    )


def _serialize_items(items, user=None):
    item_ids = [item.id for item in items]
    favorite_ids = set()
    rating_by_item = {}
    if user and user.is_authenticated:
        favorite_ids = set(
            MediaFavorite.objects.filter(user=user, item_id__in=item_ids)
            .values_list("item_id", flat=True)
        )
        rating_by_item = dict(
            MediaRating.objects.filter(user=user, item_id__in=item_ids)
            .values_list("item_id", "rating")
        )
    return [
        _catalog_item_data(item, user, favorite_ids, rating_by_item)
        for item in items
    ]


def _authenticated(request):
    if request.user.is_authenticated:
        return None
    return JsonResponse({"error": "Sign in to use this feature."}, status=401)


@require_GET
def catalog_list(request, category):
    if category != "all" and category not in VALID_CATEGORIES:
        return JsonResponse({"error": "Unknown catalog category."}, status=404)

    items = _annotated_items()
    if category != "all":
        items = items.filter(category=category)
    items = items.order_by(
        F("community_rating").desc(nulls_last=True),
        F("rating_count").desc(),
        F("top_rank").asc(nulls_last=True),
        "-created_at",
        "title",
    )
    query = request.GET.get("q", "").strip()[:100]
    if query:
        items = items.filter(title__icontains=query)
    limit = 150 if category == "all" else 100
    return JsonResponse({"items": _serialize_items(items[:limit], request.user)})


@require_GET
def omdb_search(request):
    query = request.GET.get("q", "").strip()[:100]
    category = request.GET.get("category", "")
    if not query:
        return JsonResponse({"error": "Enter a title to search."}, status=400)
    if category not in VALID_CATEGORIES:
        return JsonResponse({"error": "Choose a valid catalog category."}, status=400)

    parameters = {"s": query}
    if category in {MediaItem.Category.MOVIE, MediaItem.Category.SERIES}:
        parameters["type"] = category
    try:
        result = _omdb_request(parameters)
    except OMDbConfigurationError as error:
        return JsonResponse({"error": str(error)}, status=503)
    except OMDbError as error:
        return JsonResponse({"error": str(error)}, status=502)

    search_results = result.get("Search") or []
    imdb_ids = [item.get("imdbID") for item in search_results if item.get("imdbID")]
    existing_ids = set(
        MediaItem.objects.filter(
            imdb_id__in=imdb_ids,
            category=category,
        ).values_list("imdb_id", flat=True)
    )
    return JsonResponse({
        "results": [
            {
                "imdb_id": item.get("imdbID"),
                "title": item.get("Title", "Untitled"),
                "year": item.get("Year", "—"),
                "poster": item.get("Poster") if item.get("Poster") != "N/A" else None,
                "omdb_type": item.get("Type", ""),
                "already_added": item.get("imdbID") in existing_ids,
            }
            for item in search_results
            if item.get("imdbID")
        ],
    })


@require_POST
def add_catalog_item(request):
    auth_error = _authenticated(request)
    if auth_error:
        return auth_error

    body = _read_json(request)
    if not isinstance(body, dict):
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)
    imdb_id = str(body.get("imdb_id", "")).strip().lower()
    category = body.get("category")
    if not re.fullmatch(r"tt\d{7,10}", imdb_id):
        return JsonResponse({"error": "Choose a valid OMDb title."}, status=400)
    if not isinstance(category, str) or category not in VALID_CATEGORIES:
        return JsonResponse({"error": "Choose a valid catalog category."}, status=400)
    rating = body.get("rating")
    if type(rating) is not int or not 1 <= rating <= 10:
        return JsonResponse({"error": "Choose a rating from 1 to 10."}, status=400)

    existing_item = MediaItem.objects.filter(imdb_id=imdb_id, category=category).first()
    if existing_item:
        return JsonResponse({
            "error": (
                f'{existing_item.title} is already in the shared '
                f'{existing_item.get_category_display()} catalog.'
            ),
            "item": {"id": existing_item.id, "title": existing_item.title},
        }, status=409)

    try:
        details = _omdb_request({"i": imdb_id, "plot": "short"})
    except OMDbConfigurationError as error:
        return JsonResponse({"error": str(error)}, status=503)
    except OMDbError as error:
        return JsonResponse({"error": str(error)}, status=502)

    if not details:
        return JsonResponse({"error": "OMDb could not find that title."}, status=404)
    omdb_type = details.get("Type", "").lower()
    if category == MediaItem.Category.MOVIE and omdb_type != "movie":
        return JsonResponse({"error": "Choose a movie result for the Movies category."}, status=400)
    if category == MediaItem.Category.SERIES and omdb_type != "series":
        return JsonResponse({"error": "Choose a series result for the Series category."}, status=400)
    if category == MediaItem.Category.ANIME and "animation" not in str(details.get("Genre") or "").lower():
        return JsonResponse({"error": "OMDb does not identify this title as animation/anime."}, status=400)

    defaults = {
        "category": category,
        "omdb_type": omdb_type,
        "title": str(details.get("Title") or "Untitled")[:255],
        "year": str(details.get("Year") or "")[:24],
        "genre": str(details.get("Genre") or "")[:255],
        "length": str(details.get("Runtime") or "")[:64],
        "poster_url": "" if details.get("Poster") in {"N/A", None} else details.get("Poster", ""),
        "synopsis": "" if details.get("Plot") in {"N/A", None} else details.get("Plot", ""),
        "created_by": request.user,
    }
    try:
        with transaction.atomic():
            item, created = MediaItem.objects.get_or_create(
                imdb_id=imdb_id,
                category=category,
                defaults=defaults,
            )
            if created:
                MediaRating.objects.create(
                    user=request.user,
                    item=item,
                    rating=rating,
                )
    except IntegrityError:
        item = MediaItem.objects.get(imdb_id=imdb_id, category=category)
        created = False

    if not created:
        return JsonResponse({
            "error": f'{item.title} is already in the shared {item.get_category_display()} catalog.',
            "item": {"id": item.id, "title": item.title},
        }, status=409)

    item.community_rating = rating
    item.rating_count = 1
    return JsonResponse({
        "item": _catalog_item_data(item, request.user, rating_by_item={item.id: rating})
    }, status=201)


@require_http_methods(["DELETE"])
def delete_catalog_item(request, item_id):
    auth_error = _authenticated(request)
    if auth_error:
        return auth_error
    if not request.user.is_staff:
        return JsonResponse({"error": "Only admins can remove catalog titles."}, status=403)

    try:
        item = MediaItem.objects.get(pk=item_id)
    except MediaItem.DoesNotExist:
        return JsonResponse({"error": "Catalog title not found."}, status=404)

    item.delete()
    return JsonResponse({"deleted": True})


@require_GET
def favorites_list(request):
    auth_error = _authenticated(request)
    if auth_error:
        return auth_error

    items = _annotated_items().filter(favorites__user=request.user)
    return JsonResponse({"items": _serialize_items(items, request.user)})


@require_http_methods(["POST", "DELETE"])
def favorite_item(request, item_id):
    auth_error = _authenticated(request)
    if auth_error:
        return auth_error
    try:
        item = MediaItem.objects.get(pk=item_id)
    except MediaItem.DoesNotExist:
        return JsonResponse({"error": "Catalog title not found."}, status=404)

    if request.method == "DELETE":
        MediaFavorite.objects.filter(user=request.user, item=item).delete()
        return JsonResponse({"is_favorite": False})

    _, created = MediaFavorite.objects.get_or_create(user=request.user, item=item)
    return JsonResponse({"is_favorite": True}, status=201 if created else 200)


@require_POST
def rate_item(request, item_id):
    auth_error = _authenticated(request)
    if auth_error:
        return auth_error

    body = _read_json(request)
    if not isinstance(body, dict):
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)
    rating = body.get("rating")
    if type(rating) is not int or not 1 <= rating <= 10:
        return JsonResponse({"error": "Rating must be a whole number from 1 to 10."}, status=400)
    try:
        item = MediaItem.objects.get(pk=item_id)
    except MediaItem.DoesNotExist:
        return JsonResponse({"error": "Catalog title not found."}, status=404)

    MediaRating.objects.update_or_create(
        user=request.user,
        item=item,
        defaults={"rating": rating},
    )
    summary = item.ratings.aggregate(
        average=Avg("rating"),
        count=Count("id"),
    )
    return JsonResponse({
        "my_rating": rating,
        "community_rating": round(summary["average"], 1),
        "rating_count": summary["count"],
    })
