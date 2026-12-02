"""
AI providers for the chat assistant.

- MockProvider answers straight from the approved content with simple keyword
  matching. No external service, no API key - used for development, tests and
  as a safe default.
- AnthropicProvider calls the Claude API from the server. The API key never
  reaches the browser.

Views call get_provider() and then provider.reply(messages), where messages is
a validated list of {"role": "user"|"assistant", "content": str} ending with
the employer's latest question.
"""

import logging
import re

from django.conf import settings

from core.models import Concern, KnowledgeSnippet

from .prompts import build_system_prompt

logger = logging.getLogger(__name__)


class ChatServiceError(Exception):
    """Raised when the assistant can't answer. `user_message` is safe to show."""

    def __init__(self, user_message):
        super().__init__(user_message)
        self.user_message = user_message


UNAVAILABLE_MESSAGE = (
    "Sorry, the assistant isn't available right now. You can still read the answers "
    "to common questions, or try again in a moment."
)

BOUNDARY_REPLY = (
    "That decision is yours to make, and I can't judge whether a particular person could do a "
    "particular job. What I can suggest is to assess the candidate against the job criteria, "
    "just as you would anyone else.\n\n"
    "If they meet the standard, invite them to interview and ask them how they would approach "
    "the role. They're the best person to explain what works for them."
)

NO_MATCH_REPLY = (
    "I'm sorry, I don't have approved information about that. I can help with questions about "
    "sight loss, assistive technology, reasonable adjustments and inclusive recruitment.\n\n"
    "If your question is about this candidate's own needs, the best person to ask is the "
    "candidate."
)

# Questions asking the assistant to make or judge a hiring decision.
_DECISION_PATTERN = re.compile(
    r"\b(should|shall|do|would you)\s+(i|we|you)\b.*\b(hire|reject|employ|shortlist|turn\s+\w+\s+down|offer)\b"
    r"|\b(can|could|would)\s+(he|she|they|this candidate|the candidate)\s+(really\s+)?(do|manage|cope)\b",
    re.IGNORECASE,
)


# --- Mock provider ------------------------------------------------------------

# Keywords that point to a specific approved answer (concern slug or snippet title).
_CONCERN_KEYWORDS = {
    "how-would-they-do-this-job": ["do this job", "do the job", "do the work", "how would", "perform", "tasks", "role", "examples", "work in"],
    "specialist-equipment-cost": ["cost", "expensive", "money", "pay", "afford", "price", "funding", "access to work", "equipment", "budget"],
    "health-and-safety": ["health", "safety", "safe", "risk", "fire", "evacuat", "hazard", "danger", "accident"],
    "look-after-the-employee": ["look after", "looking after", "babysit", "care for", "supervis", "independen", "need help", "support them"],
    "say-the-wrong-thing": ["wrong thing", "offend", "language", "what to say", "words", "phrase", "see you", "terminology", "talk to", "interview question"],
    "jaws-nvda-zoomtext": ["jaws", "nvda", "zoomtext", "supernova", "narrator", "screen reader", "magnif", "software", "computer", "assistive technology"],
}
_SNIPPET_KEYWORDS = {
    "What a reasonable adjustment is": ["reasonable adjustment", "adjustment", "adapt", "accommodat"],
    "Sight loss is a spectrum": ["spectrum", "how much can", "can they see", "totally blind", "partially sighted mean", "what does blind"],
    "Employment rate": ["statistic", "how many", "unemploy", "employment rate", "percentage"],
    "Where to learn more": ["learn more", "rnib", "guide dogs", "resources", "video", "find out more"],
}


def _paragraphs_to_text(text):
    return "\n\n".join(p.strip() for p in text.split("\n\n") if p.strip())


class MockProvider:
    """Answers from approved content only. Deterministic and offline."""

    name = "mock"

    def reply(self, messages):
        question = messages[-1]["content"].lower()

        if _DECISION_PATTERN.search(question):
            return BOUNDARY_REPLY

        best_slug, best_score = None, 0
        for slug, words in _CONCERN_KEYWORDS.items():
            score = sum(1 for w in words if w in question)
            if score > best_score:
                best_slug, best_score = slug, score

        best_snippet, snippet_score = None, 0
        for title, words in _SNIPPET_KEYWORDS.items():
            score = sum(1 for w in words if w in question)
            if score > snippet_score:
                best_snippet, snippet_score = title, score

        if best_slug and best_score >= snippet_score:
            concern = Concern.objects.filter(slug=best_slug, is_published=True).first()
            if concern:
                return f"Here's what our approved information says:\n\n{_paragraphs_to_text(concern.answer)}"

        if best_snippet:
            snippet = KnowledgeSnippet.objects.filter(title=best_snippet, is_published=True).first()
            if snippet:
                source = f"\n\nSource: {snippet.source}" if snippet.source else ""
                return f"Here's what our approved information says:\n\n{snippet.body}{source}"

        return NO_MATCH_REPLY


# --- Claude provider ------------------------------------------------------------

# Models that support server-side refusal fallbacks ("fallbacks": "default").
_FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-fable-5-1"}

REFUSAL_REPLY = (
    "Sorry, I can't help with that one. I'm here to answer questions about sight loss, "
    "assistive technology, reasonable adjustments and inclusive recruitment."
)


class AnthropicProvider:
    """Calls Claude through the official Anthropic SDK."""

    name = "anthropic"

    def __init__(self, api_key, model):
        import anthropic  # imported here so the mock path never needs the SDK

        self._anthropic = anthropic
        # Short timeout: the employer is waiting on a web page. The SDK retries
        # connection errors, 429s and 5xx responses twice by default.
        self.client = anthropic.Anthropic(api_key=api_key, timeout=45.0, max_retries=2)
        self.model = model

    def reply(self, messages):
        anthropic = self._anthropic
        request = {
            "model": self.model,
            "max_tokens": 2000,
            # The system prompt is identical on every request, so cache it.
            "system": [{"type": "text", "text": build_system_prompt(), "cache_control": {"type": "ephemeral"}}],
            "messages": messages,
            # Chat answers are short and factual: low effort keeps them fast and cheap.
            "output_config": {"effort": "low"},
        }

        try:
            if self.model in _FALLBACK_MODELS:
                # If a safety classifier declines, the API retries on a fallback model.
                response = self.client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request
                )
            else:
                response = self.client.messages.create(**request)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            logger.error("Claude API rejected the API key - check ANTHROPIC_API_KEY.")
            raise ChatServiceError(UNAVAILABLE_MESSAGE)
        except anthropic.BadRequestError as exc:
            logger.error("Claude API bad request: %s", exc.message)
            raise ChatServiceError(UNAVAILABLE_MESSAGE)
        except anthropic.RateLimitError:
            logger.warning("Claude API rate limit reached.")
            raise ChatServiceError("The assistant is busy right now. Please try again in a minute.")
        except anthropic.APIStatusError as exc:
            logger.error("Claude API error %s.", exc.status_code)
            raise ChatServiceError(UNAVAILABLE_MESSAGE)
        except anthropic.APIConnectionError:  # includes timeouts
            logger.error("Could not reach the Claude API.")
            raise ChatServiceError(UNAVAILABLE_MESSAGE)

        if response.stop_reason == "refusal":
            return REFUSAL_REPLY

        text = "\n\n".join(block.text for block in response.content if block.type == "text").strip()
        if not text:
            raise ChatServiceError(UNAVAILABLE_MESSAGE)
        if response.stop_reason == "max_tokens":
            text += "\n\n(That answer was cut short. Ask me to continue if you'd like more.)"
        return text


def get_provider():
    """Return the provider chosen in settings, falling back to the mock safely."""
    if settings.AI_PROVIDER == "anthropic":
        if settings.ANTHROPIC_API_KEY:
            return AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.AI_MODEL)
        logger.warning("AI_PROVIDER is 'anthropic' but ANTHROPIC_API_KEY is empty; using the mock provider.")
    return MockProvider()
