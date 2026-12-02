"""
Profile pictures (avatars) for job seekers.

Each account can show a letter, a picture (icon) or an uploaded photo, on a
background colour they choose. Uploaded photos are kept in the database (as a
small square WebP image), because Heroku's disk is wiped on every deploy.
"""

import re

from django.conf import settings
from django.db import models

# Preset background colours. Text and icons on them are white or near-black,
# whichever contrasts more (see Profile.text_colour); every preset reaches at
# least 5:1.
AVATAR_COLOURS = [
    ("#1558b0", "Blue"),
    ("#0b2545", "Navy"),
    ("#0f766e", "Teal"),
    ("#15803d", "Green"),
    ("#6d28d9", "Purple"),
    ("#be185d", "Pink"),
    ("#b91c1c", "Red"),
    ("#c2410c", "Orange"),
    ("#475569", "Grey"),
    ("#bfdbfe", "Sky"),
    ("#fde68a", "Yellow"),
]
DEFAULT_COLOUR = AVATAR_COLOURS[0][0]

# Avatar styles. "initial" is the first letter of the username; "photo" is
# only offered once a photo has been uploaded. Icons live in
# templates/icons/avatar-<key>.svg.
AVATAR_ICONS = [
    ("user", "Person"),
    ("cat", "Cat"),
    ("dog", "Dog"),
    ("dove", "Bird"),
    ("star", "Star"),
    ("heart", "Heart"),
    ("leaf", "Leaf"),
    ("music", "Music"),
    ("rocket", "Rocket"),
]
AVATAR_STYLES = [("initial", "Letter")] + AVATAR_ICONS + [("photo", "Your photo")]

HEX_COLOUR = re.compile(r"^#[0-9a-f]{6}$")
DARK_TEXT = "#0b1626"
LIGHT_TEXT = "#ffffff"


def relative_luminance(hex_colour):
    """WCAG relative luminance of a "#rrggbb" colour."""
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    la, lb = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def text_colour_for(background):
    """White or near-black, whichever is easier to read on the background."""
    if contrast_ratio(background, LIGHT_TEXT) >= contrast_ratio(background, DARK_TEXT):
        return LIGHT_TEXT
    return DARK_TEXT


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    avatar = models.CharField(max_length=20, choices=AVATAR_STYLES, default="initial")
    avatar_colour = models.CharField(max_length=7, default=DEFAULT_COLOUR)
    # A 256×256 WebP image. Not loaded unless needed (see avatar_for).
    photo = models.BinaryField(null=True, blank=True, editable=False)
    photo_updated = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Profile for {self.user}"

    @property
    def has_photo(self):
        return self.photo_updated is not None

    @property
    def colour(self):
        colour = (self.avatar_colour or "").lower()
        return colour if HEX_COLOUR.match(colour) else DEFAULT_COLOUR

    @property
    def text_colour(self):
        return text_colour_for(self.colour)

    @property
    def style(self):
        """The style to draw: falls back to the letter if the photo has gone."""
        if self.avatar == "photo" and not self.has_photo:
            return "initial"
        return self.avatar


def profile_for(user, with_photo=False):
    """The user's profile, or an unsaved default one (so pages never write to
    the database just by being viewed). The photo bytes are skipped unless asked for."""
    queryset = Profile.objects.filter(user=user)
    if not with_photo:
        queryset = queryset.defer("photo")
    return queryset.first() or Profile(user=user)
