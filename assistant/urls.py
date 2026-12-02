from django.urls import path

from . import views

app_name = "assistant"

urlpatterns = [
    path("", views.chat_page, name="chat_page"),
    # POST /assistant/chat/ (JSON) is added in Stage 4.
]
