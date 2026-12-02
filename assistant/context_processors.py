from django.conf import settings


def assistant(request):
    """Tell templates whether answers come from Claude or the offline demo mode."""
    uses_claude = settings.AI_PROVIDER == "anthropic" and bool(settings.ANTHROPIC_API_KEY)
    return {
        "ai_uses_claude": uses_claude,
        "ai_max_question_chars": settings.AI_MAX_QUESTION_CHARS,
    }
