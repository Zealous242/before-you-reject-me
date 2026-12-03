"""
The employer journey: five steps, in order. This is the one place to change
their names or order; the navigation bar and the progress indicator both
read from here (see the `journey` context processor below).

There is no completion tracking, so steps are described as "previous",
"current" or "upcoming" relative to the page being viewed, never as
"completed" just because someone opened them.
"""

from django.urls import reverse

# (URL name, label, other URL names that belong to the same step)
JOURNEY_STEPS = [
    ("core:home", "Welcome", ()),
    ("core:concerns", "Common questions", ("core:concern_detail",)),
    ("core:fair_recruitment", "Fair recruitment", ()),
    ("core:next_steps", "Next steps", ()),
    ("core:final_reflection", "Final reflection", ()),
]


def current_step_number(view_name):
    """The step (1-5) a page belongs to, or None for pages outside the journey."""
    for number, (url_name, _label, also) in enumerate(JOURNEY_STEPS, start=1):
        if view_name == url_name or view_name in also:
            return number
    return None


def journey(request):
    """
    Context processor: the journey steps for every template.

    journey_steps: a list of dicts with number, label, url, state
        ("previous", "current", "upcoming", or None off the journey),
        is_current, and is_page (this exact page, not one inside the step).
    current_step / current_step_label / total_steps / next_step: only
        meaningful on journey pages (current_step is None elsewhere).
    """
    match = getattr(request, "resolver_match", None)
    view_name = match.view_name if match else None
    current = current_step_number(view_name)

    steps = []
    for number, (url_name, label, _also) in enumerate(JOURNEY_STEPS, start=1):
        if current is None:
            state = None
        elif number < current:
            state = "previous"
        elif number == current:
            state = "current"
        else:
            state = "upcoming"
        steps.append({
            "number": number,
            "label": label,
            "url": reverse(url_name),
            "state": state,
            "is_current": number == current,
            "is_page": view_name == url_name,
        })

    return {
        "journey_steps": steps,
        "total_steps": len(steps),
        "current_step": current,
        "current_step_label": steps[current - 1]["label"] if current else "",
        "next_step": steps[current] if current and current < len(steps) else None,
    }
