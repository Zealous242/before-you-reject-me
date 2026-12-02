"""
Account forms for job seekers.

We collect only what's needed: an email address (used to sign in) and a
password. The email is stored as Django's `username`, lower-cased, so people
sign in with their email address.
"""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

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
