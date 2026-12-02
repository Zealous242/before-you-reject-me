from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render

from .models import CandidateLink, Concern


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
    return render(request, "core/concerns.html", {"concerns": items})


def concern_detail(request, slug):
    """One concern and its approved answer, with next/back navigation."""
    concern = get_object_or_404(Concern, slug=slug, is_published=True)
    next_concern = (
        Concern.objects.filter(is_published=True, order__gt=concern.order).order_by("order").first()
    )
    return render(
        request,
        "core/answer.html",
        {"concern": concern, "next_concern": next_concern},
    )


def fair_recruitment(request):
    return render(request, "core/fair_recruitment.html")


def next_steps(request):
    return render(request, "core/next_steps.html")
