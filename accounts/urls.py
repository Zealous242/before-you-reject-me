from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("sign-in/", views.ThrottledLoginView.as_view(), name="login"),
    path("sign-out/", views.SignOutView.as_view(), name="logout"),
    path("my-links/", views.my_links, name="my_links"),
    path("my-links/<slug:slug>/delete/", views.delete_link, name="delete_link"),
    path("settings/", views.account_settings, name="settings"),
    path("settings/photo.webp", views.avatar_photo, name="avatar_photo"),
    path("delete/", views.delete_account, name="delete_account"),
]
