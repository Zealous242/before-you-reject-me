"""
Account forms for job seekers.

We collect only what's needed: an email address (used to sign in) and a
password. The email is stored as Django's `username`, lower-cased, so people
sign in with their email address.
"""

import io

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.utils import timezone
from PIL import Image, ImageOps

from .models import AVATAR_COLOURS, AVATAR_STYLES, HEX_COLOUR

User = get_user_model()

PASSWORD_HINT = (
    "Use at least 8 characters. Avoid common passwords, passwords made only of "
    "numbers, and anything too similar to your email address."
)


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        label="Email address",
        max_length=150,
        widget=forms.EmailInput(attrs={"autocomplete": "email", "spellcheck": "false"}),
        error_messages={
            "required": "Enter your email address.",
            "invalid": "Enter an email address in the right format, like name@example.com.",
        },
    )

    class Meta:
        model = User
        fields = ("email",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "Create a password"
        self.fields["password1"].help_text = PASSWORD_HINT
        self.fields["password1"].widget.attrs["autocomplete"] = "new-password"
        self.fields["password1"].error_messages["required"] = "Create a password."
        self.fields["password2"].label = "Confirm your password"
        self.fields["password2"].help_text = ""
        self.fields["password2"].widget.attrs["autocomplete"] = "new-password"
        self.fields["password2"].error_messages["required"] = "Enter your password again to confirm it."

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username__iexact=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists. Try signing in instead.")
        return email

    def _post_clean(self):
        # Set the username before Django validates the password, so the
        # "too similar to your email" check works.
        email = self.cleaned_data.get("email")
        if email:
            self.instance.username = email
            self.instance.email = email
        super()._post_clean()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "The email address or password is incorrect. Please try again.",
        "inactive": "This account has been deactivated.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email address"
        self.fields["username"].widget = forms.EmailInput(
            attrs={"autocomplete": "email", "spellcheck": "false", "autofocus": True}
        )
        self.fields["username"].error_messages["required"] = "Enter your email address."
        self.fields["password"].error_messages["required"] = "Enter your password."
        self.fields["password"].widget.attrs["autocomplete"] = "current-password"

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class ChangeEmailForm(forms.Form):
    """Change the sign-in email address. Needs the current password, because
    the email is what people sign in with."""

    new_email = forms.EmailField(
        label="New email address",
        max_length=150,
        widget=forms.EmailInput(attrs={"autocomplete": "email", "spellcheck": "false"}),
        error_messages={
            "required": "Enter your new email address.",
            "invalid": "Enter an email address in the right format, like name@example.com.",
        },
    )
    current_password = forms.CharField(
        label="Your current password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        error_messages={"required": "Enter your current password."},
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_new_email(self):
        email = self.cleaned_data["new_email"].strip().lower()
        if email == self.user.email.lower():
            raise forms.ValidationError("That's already your email address.")
        taken = User.objects.exclude(pk=self.user.pk).filter(username__iexact=email).exists() or \
            User.objects.exclude(pk=self.user.pk).filter(email__iexact=email).exists()
        if taken:
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]
        if not self.user.check_password(password):
            raise forms.ValidationError("That password is incorrect.")
        return password

    def save(self):
        self.user.username = self.cleaned_data["new_email"]
        self.user.email = self.cleaned_data["new_email"]
        self.user.save(update_fields=["username", "email"])
        return self.user


class AccessiblePasswordChangeForm(PasswordChangeForm):
    """Django's password change form with plain-English labels and hints."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Your current password"
        self.fields["old_password"].widget.attrs["autocomplete"] = "current-password"
        self.fields["old_password"].widget.attrs.pop("autofocus", None)
        self.fields["old_password"].error_messages["required"] = "Enter your current password."
        self.fields["new_password1"].label = "New password"
        self.fields["new_password1"].help_text = PASSWORD_HINT
        self.fields["new_password1"].error_messages["required"] = "Enter a new password."
        self.fields["new_password2"].label = "Confirm your new password"
        self.fields["new_password2"].help_text = ""
        self.fields["new_password2"].error_messages["required"] = "Enter your new password again to confirm it."
        self.error_messages = {**self.error_messages, "password_incorrect": "That password is incorrect."}


# --- Profile picture ------------------------------------------------------------

class AvatarForm(forms.Form):
    """Choose a letter, picture or your photo, on a background colour."""

    avatar = forms.ChoiceField(
        label="Choose your picture",
        widget=forms.RadioSelect,
        error_messages={"required": "Choose a picture.", "invalid_choice": "Choose one of the pictures shown."},
    )
    colour = forms.ChoiceField(
        label="Choose a background colour",
        choices=AVATAR_COLOURS + [("custom", "Custom colour")],
        widget=forms.RadioSelect,
        error_messages={"required": "Choose a background colour.", "invalid_choice": "Choose one of the colours shown."},
    )
    custom_colour = forms.CharField(label="Your custom colour", required=False, max_length=7)

    def __init__(self, profile, *args, **kwargs):
        self.profile = profile
        super().__init__(*args, **kwargs)
        styles = [choice for choice in AVATAR_STYLES if choice[0] != "photo" or profile.has_photo]
        self.fields["avatar"].choices = styles
        if not self.is_bound:
            preset = profile.colour in dict(AVATAR_COLOURS)
            self.initial = {
                "avatar": profile.style,
                "colour": profile.colour if preset else "custom",
                "custom_colour": profile.colour,
            }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("colour") == "custom":
            custom = (cleaned.get("custom_colour") or "").strip().lower()
            if not HEX_COLOUR.match(custom):
                self.add_error("custom_colour", "Choose your custom colour, or pick one of the colours shown.")
            else:
                cleaned["custom_colour"] = custom
        return cleaned

    def save(self):
        colour = self.cleaned_data["colour"]
        self.profile.avatar = self.cleaned_data["avatar"]
        self.profile.avatar_colour = self.cleaned_data["custom_colour"] if colour == "custom" else colour
        self.profile.save()
        return self.profile


PHOTO_MAX_BYTES = 5 * 1024 * 1024
PHOTO_SIZE = 256


class PhotoForm(forms.Form):
    """Upload a photo. It's cropped to a square and shrunk to 256×256."""

    photo = forms.ImageField(
        label="Upload a photo",
        help_text="A JPEG, PNG, GIF or WebP image, up to 5 MB. It will be cropped to a square.",
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/gif,image/webp"}),
        error_messages={
            "required": "Choose a photo to upload.",
            "invalid_image": "That file isn't a photo we can use. Choose a JPEG, PNG, GIF or WebP image.",
            "empty": "That file is empty. Choose a different photo.",
        },
    )

    def clean_photo(self):
        photo = self.cleaned_data["photo"]
        if photo.size > PHOTO_MAX_BYTES:
            raise forms.ValidationError("That photo is too big. Choose one that's 5 MB or smaller.")
        try:
            self.processed = process_photo(photo)
        except (OSError, ValueError, Image.DecompressionBombError):
            raise forms.ValidationError("That file isn't a photo we can use. Choose a JPEG, PNG, GIF or WebP image.")
        return photo

    def save(self, profile):
        profile.photo = self.processed
        profile.photo_updated = timezone.now()
        profile.avatar = "photo"
        profile.save()
        return profile


def process_photo(upload):
    """Square-crop, resize and re-encode as WebP. Re-encoding also drops any
    hidden data in the original file, such as location (EXIF)."""
    upload.seek(0)
    with Image.open(upload) as image:
        image = ImageOps.exif_transpose(image)  # respect phone camera rotation
        image = image.convert("RGBA" if image.mode in ("RGBA", "LA", "P") else "RGB")
        image = ImageOps.fit(image, (PHOTO_SIZE, PHOTO_SIZE), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, "WEBP", quality=85)
    return buffer.getvalue()
