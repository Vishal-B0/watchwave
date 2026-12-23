import json

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST


def _user_payload(user):
    return {
        "id": user.id,
        "username": user.get_username(),
        "email": user.email,
        "is_admin": user.is_staff,
    }


def _request_data(request):
    try:
        return json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


@require_GET
@ensure_csrf_cookie
def csrf_cookie(request):
    return JsonResponse({"csrfToken": get_token(request)})


@require_GET
def current_user(request):
    if not request.user.is_authenticated:
        return JsonResponse({"user": None})
    return JsonResponse({"user": _user_payload(request.user)})


@require_POST
def register_user(request):
    data = _request_data(request)
    if not isinstance(data, dict):
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)

    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")
    if not username or not email or not isinstance(password, str):
        return JsonResponse({"error": "Username, email, and password are required."}, status=400)
    if len(username) > 150:
        return JsonResponse({"error": "Username must be 150 characters or fewer."}, status=400)
    user_model = get_user_model()
    try:
        user_model._meta.get_field("username").clean(username, None)
        validate_email(email)
    except ValidationError as error:
        return JsonResponse({"error": " ".join(error.messages)}, status=400)
    if user_model.objects.filter(username__iexact=username).exists():
        return JsonResponse({"error": "That username is already taken."}, status=409)
    if user_model.objects.filter(email__iexact=email).exists():
        return JsonResponse({"error": "An account with that email already exists."}, status=409)

    candidate = user_model(username=username, email=email)
    try:
        validate_password(password, user=candidate)
    except ValidationError as error:
        return JsonResponse({"error": " ".join(error.messages)}, status=400)

    try:
        user = user_model.objects.create_user(
            username=username,
            email=email,
            password=password,
        )
    except ValidationError as error:
        return JsonResponse({"error": " ".join(error.messages)}, status=400)

    login(request, user)
    return JsonResponse({"user": _user_payload(user)}, status=201)


@require_POST
def login_user(request):
    data = _request_data(request)
    if not isinstance(data, dict):
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)

    identifier = str(data.get("identifier", "")).strip()
    password = data.get("password", "")
    if not identifier or not isinstance(password, str) or not password:
        return JsonResponse({"error": "Username/email and password are required."}, status=400)

    user_model = get_user_model()
    user_by_email = user_model.objects.filter(email__iexact=identifier).first()
    username = user_by_email.get_username() if user_by_email else identifier
    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({"error": "Username/email or password is incorrect."}, status=401)

    login(request, user)
    return JsonResponse({"user": _user_payload(user)})


@require_POST
def logout_user(request):
    logout(request)
    return JsonResponse({"user": None})
