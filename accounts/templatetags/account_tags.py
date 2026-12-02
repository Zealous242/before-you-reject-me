"""Template helpers for account display."""

from django import template
from django.urls import reverse

register = template.Library()


@register.filter
def email_name(email):
    """
    The part of an email address before the "@", used as the visible
    username in the header (accounts sign in with their email address).
    Usage: {{ user.email|email_name }}
    """
    if not email:
        return ""
    return str(email).split("@", 1)[0]


@register.filter(name="avatar_initial")
def initial_for(user):
    """The first letter of the username, as a capital; "?" if there isn't one."""
    name = email_name(getattr(user, "email", "")) or getattr(user, "username", "")
    for character in name:
        if character.isalnum():
            return character.upper()
    return "?"


@register.inclusion_tag("partials/avatar.html")
def user_avatar(user, size="sm", profile=None, style=None):
    """
    The user's profile picture: a letter, an icon or their photo, on their
    background colour. Always decorative (aria-hidden): the username or
    a label is shown next to it.
    Usage: {% user_avatar user %} or {% user_avatar user "xl" profile=profile %}
    `style` draws a particular style instead of the saved one (settings page).
    """
    from accounts.models import profile_for

    if profile is None:
        profile = profile_for(user)
    style = style or profile.style
    photo_url = ""
    if style == "photo" and profile.has_photo:
        photo_url = f"{reverse('accounts:avatar_photo')}?v={int(profile.photo_updated.timestamp())}"
    return {
        "size": size,
        "style": style,
        "background": profile.colour,
        "text_colour": profile.text_colour,
        "initial": initial_for(user),
        "icon": f"icons/avatar-{style}.svg",
        "photo_url": photo_url,
    }


@register.simple_tag
def avatar_profile(user):
    """Load the profile once for several avatars: {% avatar_profile user as profile %}"""
    from accounts.models import profile_for

    return profile_for(user)
