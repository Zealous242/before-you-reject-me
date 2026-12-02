from django.urls import path

from . import views

app_name = "assistant"

urlpatterns = [
    path("", views.chat_page, name="chat_page"),
    path("chat/", views.chat_api, name="chat_api"),
]
