import json
import time

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .services import ChatServiceError, get_provider

# Per-visitor rate limit (stored in the session): at most N questions per window.
RATE_LIMIT_COUNT = 20
RATE_LIMIT_WINDOW_SECONDS = 10 * 60
MAX_ASSISTANT_CHARS = 4000  # previous answers echoed back by the browser


def chat_page(request):
    """Full-page version of the assistant."""
    return render(request, "assistant/chat.html")


class InvalidChat(Exception):
    pass


def validate_conversation(payload):
    """
    Turn the browser's JSON into a safe `messages` list for the provider.

    The browser keeps the conversation (in sessionStorage, on the employer's
    device) and sends it with each question, so nothing is stored on the
    server. Because it comes from the browser, it is checked strictly here.
    """
    if not isinstance(payload, dict):
        raise InvalidChat("Invalid request.")

    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        raise InvalidChat("Please type a question.")
    message = message.strip()
    if len(message) > settings.AI_MAX_QUESTION_CHARS:
        raise InvalidChat(f"Please keep your question under {settings.AI_MAX_QUESTION_CHARS} characters.")

    history = payload.get("history", [])
    if not isinstance(history, list):
        raise InvalidChat("Invalid request.")

    cleaned = []
    for item in history:
        if not isinstance(item, dict):
            raise InvalidChat("Invalid request.")
        role, content = item.get("role"), item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str) or not content.strip():
            raise InvalidChat("Invalid request.")
        limit = settings.AI_MAX_QUESTION_CHARS if role == "user" else MAX_ASSISTANT_CHARS
        cleaned.append({"role": role, "content": content.strip()[:limit]})

    # Keep only the most recent complete turns, starting with a question.
    max_items = settings.AI_MAX_HISTORY_TURNS * 2
    cleaned = cleaned[-max_items:]
    while cleaned and cleaned[0]["role"] != "user":
        cleaned.pop(0)

    # Roles must alternate user/assistant and the history must end with an answer.
    for i, item in enumerate(cleaned):
        expected = "user" if i % 2 == 0 else "assistant"
        if item["role"] != expected:
            raise InvalidChat("Invalid request.")
    if cleaned and cleaned[-1]["role"] != "assistant":
        raise InvalidChat("Invalid request.")

    return cleaned + [{"role": "user", "content": message}]


def _rate_limited(request):
    now = time.time()
    recent = [t for t in request.session.get("chat_times", []) if now - t < RATE_LIMIT_WINDOW_SECONDS]
    if len(recent) >= RATE_LIMIT_COUNT:
        request.session["chat_times"] = recent
        return True
    request.session["chat_times"] = recent + [now]
    return False


@require_POST
def chat_api(request):
    """
    POST /assistant/chat/  (JSON, CSRF-protected)
    Body:     {"message": "...", "history": [{"role": "user"|"assistant", "content": "..."}]}
    Success:  {"reply": "...", "provider": "mock"|"anthropic"}
    Failure:  {"error": "..."} with status 400, 429 or 503
    """
    try:
        payload = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid request."}, status=400)

    try:
        messages = validate_conversation(payload)
    except InvalidChat as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    if _rate_limited(request):
        return JsonResponse(
            {"error": "You've asked a lot of questions in a short time. Please wait a few minutes and try again."},
            status=429,
        )

    provider = get_provider()
    try:
        reply = provider.reply(messages)
    except ChatServiceError as exc:
        return JsonResponse({"error": exc.user_message}, status=503)

    return JsonResponse({"reply": reply, "provider": provider.name})
