from django.shortcuts import render


def chat_page(request):
    """Full-page version of the assistant (Stage 4 adds the working chat)."""
    return render(request, "assistant/chat.html")
