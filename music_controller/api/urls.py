from django.urls import path
from . import catalog_views
from . import auth_views

urlpatterns = [
    path("csrf/", auth_views.csrf_cookie, name="csrf-cookie"),
    path("auth/me/", auth_views.current_user, name="current-user"),
    path("auth/register/", auth_views.register_user, name="auth-register"),
    path("auth/login/", auth_views.login_user, name="auth-login"),
    path("auth/logout/", auth_views.logout_user, name="auth-logout"),
    path("catalog/search/", catalog_views.omdb_search, name="catalog-search"),
    path("catalog/add/", catalog_views.add_catalog_item, name="catalog-add"),
    path("catalog/item/<int:item_id>/", catalog_views.delete_catalog_item, name="catalog-delete"),
    path("catalog/item/<int:item_id>/rating/", catalog_views.rate_item, name="catalog-rate"),
    path("favorites/", catalog_views.favorites_list, name="favorites-list"),
    path("favorites/<int:item_id>/", catalog_views.favorite_item, name="favorite-item"),
    path("catalog/<str:category>/", catalog_views.catalog_list, name="catalog-list"),
]