"""
Content models for the employer journey.

All educational text lives here (and in core/fixtures/content.json) rather than
being hard-coded in templates, so it can be edited in Django admin and reused
by the AI assistant as its approved knowledge source.
"""

import secrets

from django.conf import settings
from django.db import models
from django.urls import reverse


class GuideCharacter(models.Model):
    """A friendly character the candidate can choose to welcome the employer."""

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    image = models.CharField(
        max_length=200,
        help_text="Path inside the static folder, e.g. images/guides/otter.svg",
    )
    alt_text = models.CharField(
        max_length=200,
        help_text="Short description read by screen readers.",
    )
    greeting = models.TextField(help_text="What the guide says on the welcome screen.")
    is_default = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class Resource(models.Model):
    """
    An approved external resource, e.g. a film of blind and partially sighted
    people at work. Only add resources from trusted sources (such as the
    hackathon brief) - never invented examples.
    """

    title = models.CharField(max_length=150)
    url = models.URLField()
    description = models.TextField(help_text="One or two plain-English sentences.")
    organisation = models.CharField(max_length=120)
    format_note = models.CharField(
        max_length=60,
        help_text="Tells people what to expect before following the link, e.g. 'video on Facebook'.",
    )
    show_on_next_steps = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title


class Concern(models.Model):
    """A common employer worry and its approved, plain-English answer."""

    # Decorative card icons. Each value matches a file in templates/icons/.
    ICON_CHOICES = [
        ("", "No icon"),
        ("work", "Briefcase (work)"),
        ("pound", "Pound sign (cost)"),
        ("safety", "Shield (health and safety)"),
        ("person", "Person (independence)"),
        ("chat", "Speech bubbles (conversation)"),
        ("computer", "Computer (technology)"),
    ]

    slug = models.SlugField(unique=True)
    question = models.CharField(max_length=200)
    summary = models.CharField(
        max_length=200,
        help_text="One-line teaser shown on the question card.",
    )
    icon = models.CharField(
        max_length=20,
        choices=ICON_CHOICES,
        blank=True,
        help_text="Small decorative icon on the question card (hidden from screen readers).",
    )
    answer = models.TextField(help_text="Short approved answer. Blank lines separate paragraphs.")
    detail = models.TextField(blank=True, help_text="Optional 'Read more' content.")
    resources = models.ManyToManyField(
        Resource,
        blank=True,
        related_name="concerns",
        help_text="Examples to show with this answer, e.g. people at work.",
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.question

    def get_absolute_url(self):
        return reverse("core:concern_detail", args=[self.slug])

    @property
    def answer_paragraphs(self):
        return [p.strip() for p in self.answer.split("\n\n") if p.strip()]

    @property
    def detail_paragraphs(self):
        return [p.strip() for p in self.detail.split("\n\n") if p.strip()]

    @property
    def published_resources(self):
        return self.resources.filter(is_published=True)


class KnowledgeSnippet(models.Model):
    """Extra approved facts the AI assistant may draw on."""

    topic = models.CharField(max_length=60, help_text="e.g. Assistive technology, Language, Adjustments")
    title = models.CharField(max_length=120)
    body = models.TextField()
    source = models.CharField(max_length=200, blank=True, help_text="Where this information comes from.")
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["topic", "title"]

    def __str__(self):
        return f"{self.topic}: {self.title}"


def generate_link_slug():
    return secrets.token_urlsafe(6)


class CandidateLink(models.Model):
    """
    A shareable link a candidate sends to an employer (/r/<slug>/).

    Deliberately stores no personal information - only which guide to show.
    """

    slug = models.SlugField(unique=True, default=generate_link_slug)
    guide = models.ForeignKey(GuideCharacter, on_delete=models.SET_NULL, null=True, blank=True)
    # Optional: set when a signed-in job seeker creates the link, so they can
    # manage it later. Deleting the account deletes its links too.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="candidate_links",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    open_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"/r/{self.slug}/"

    def get_absolute_url(self):
        return reverse("core:candidate_link", args=[self.slug])
