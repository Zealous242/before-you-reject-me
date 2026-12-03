from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render

from .actions import INCLUSIVE_ACTIONS, RECRUITMENT_CHECKLIST
from .final_reflection import ACTION_PLAN_FIELDS, FINAL_QUESTIONS
from .forms import CreateLinkForm
from .models import CandidateLink, Concern, GuideCharacter, Resource
from .reflection import REFLECTIONS

VIEWED_SESSION_KEY = "viewed_concerns"

# The journey steps and progress indicator come from core/journey.py (a
# context processor), so the views don't need to pass them.


# --- Employer journey -----------------------------------------------------------


def home(request):
    """Welcome screen with the guide character."""
    return render(request, "core/home.html")


def candidate_link(request, slug):
    """
    Entry point for a candidate's shared link (/r/<slug>/).

    Remembers the candidate's chosen guide for this visit, then shows the
    welcome screen. No personal information is involved.
    """
    link = get_object_or_404(CandidateLink, slug=slug)
    CandidateLink.objects.filter(pk=link.pk).update(open_count=F("open_count") + 1)
    if link.guide:
        request.session["guide_slug"] = link.guide.slug
    return redirect("core:home")


def concerns(request):
    """Grid of common employer concerns."""
    items = Concern.objects.filter(is_published=True)
    viewed = set(request.session.get(VIEWED_SESSION_KEY, []))
    context = {
        "concerns": items,
        "viewed": viewed,
        "viewed_count": sum(1 for c in items if c.slug in viewed),
    }
    return render(request, "core/concerns.html", context)


def concern_detail(request, slug):
    """One concern and its approved answer, with next/back navigation."""
    concern = get_object_or_404(Concern, slug=slug, is_published=True)

    viewed = request.session.get(VIEWED_SESSION_KEY, [])
    if concern.slug not in viewed:
        request.session[VIEWED_SESSION_KEY] = viewed + [concern.slug]

    published = Concern.objects.filter(is_published=True)
    next_concern = published.filter(order__gt=concern.order).order_by("order").first()
    position = published.filter(order__lte=concern.order).count()

    context = {
        "concern": concern,
        "next_concern": next_concern,
        "position": position,
        "total": published.count(),
    }
    return render(request, "core/answer.html", context)


def fair_recruitment(request):
    """Reflection exercise before deciding (content in core/reflection.py)."""
    return render(request, "core/fair_recruitment.html", {"reflections": REFLECTIONS})


def next_steps(request):
    """Practical actions, a checklist and resources (content in core/actions.py)."""
    context = {
        "work_examples": Resource.objects.filter(is_published=True, show_on_next_steps=True),
        "actions": INCLUSIVE_ACTIONS,
        "checklist": RECRUITMENT_CHECKLIST,
    }
    return render(request, "core/next_steps.html", context)


def final_reflection(request):
    """
    The last step: reflection questions, a personal action plan and a summary
    of the journey (content in core/final_reflection.py). What people write
    stays in their browser tab; nothing is submitted or stored here.
    """
    context = {"questions": FINAL_QUESTIONS, "plan_fields": ACTION_PLAN_FIELDS}
    return render(request, "core/final_reflection.html", context)


# --- Candidate tools -----------------------------------------------------------


def create_link(request):
    """
    Candidate chooses a guide and gets a shareable link.

    Uses Post/Redirect/Get so refreshing the result page doesn't create
    duplicate links. Stores no personal information.
    """
    if request.method == "POST":
        form = CreateLinkForm(request.POST)
        if form.is_valid():
            owner = request.user if request.user.is_authenticated else None
            link = CandidateLink.objects.create(guide=form.cleaned_data["guide"], owner=owner)
            return redirect("core:link_created", slug=link.slug)
    else:
        default = GuideCharacter.objects.filter(is_default=True).first()
        form = CreateLinkForm(initial={"guide": default.pk if default else None})

    return render(
        request,
        "core/create_link.html",
        {"form": form, "guides": GuideCharacter.objects.all()},
    )


def link_created(request, slug):
    link = get_object_or_404(CandidateLink, slug=slug)
    share_url = request.build_absolute_uri(link.get_absolute_url())
    return render(request, "core/link_created.html", {"link": link, "share_url": share_url})
