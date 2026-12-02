"""
Accounts for job seekers: register, sign in, sign out, manage links and
delete the account. Employers never need an account.
"""

import hashlib

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.cache import cache
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from core.models import CandidateLink

from .forms import LoginForm, RegisterForm

LOCKED_MESSAGE = (
    "There have been too many unsuccessful attempts to sign in. "
    "For your security, please wait 15 minutes and try again."
)


# --- Sign-in throttling ----------------------------------------------------------


def client_ip(request):
    """The visitor's IP address. Heroku's router appends the real address to
    X-Forwarded-For, so we only trust that header (its last value) on Heroku."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if getattr(settings, "ON_HEROKU", False) and forwarded:
        return forwarded.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def _failure_keys(request, email):
    email_hash = hashlib.sha256(email.encode()).hexdigest()  # don't keep raw emails in the cache
    return [f"login-fail:ip:{client_ip(request)}", f"login-fail:email:{email_hash}"]


def is_locked(request, email):
    return any((cache.get(key) or 0) >= settings.LOGIN_MAX_FAILURES for key in _failure_keys(request, email))


def record_failure(request, email):
    for key in _failure_keys(request, email):
        cache.add(key, 0, settings.LOGIN_LOCKOUT_SECONDS)
        try:
            cache.incr(key)
        except ValueError:  # expired between add and incr
            cache.set(key, 1, settings.LOGIN_LOCKOUT_SECONDS)


def clear_failures(request, email):
    cache.delete_many(_failure_keys(request, email))


def _safe_next(request, fallback="accounts:my_links"):
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return target
    return fallback


# --- Views ------------------------------------------------------------------------


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:my_links")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Your account has been created and you're signed in.")
            return redirect(_safe_next(request))
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form, "next": _safe_next(request, "")})


class ThrottledLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        email = request.POST.get("username", "").strip().lower()
        if is_locked(request, email):
            form = self.get_form_class()(request)
            context = self.get_context_data(form=form, locked_message=LOCKED_MESSAGE)
            return self.render_to_response(context, status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        record_failure(self.request, self.request.POST.get("username", "").strip().lower())
        return super().form_invalid(form)

    def form_valid(self, form):
        clear_failures(self.request, form.cleaned_data["username"])
        messages.success(self.request, "You're signed in.")
        return super().form_valid(form)


class SignOutView(LogoutView):
    """Sign-out only accepts POST (a button, not a link), so other sites can't sign people out."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, "You've signed out.")
        return response


@login_required
def my_links(request):
    links = request.user.candidate_links.select_related("guide").order_by("-created_at")
    items = [{"link": link, "share_url": request.build_absolute_uri(link.get_absolute_url())} for link in links]
    return render(request, "accounts/my_links.html", {"items": items})


@login_required
def delete_link(request, slug):
    # Only the owner can see or delete a link; anyone else gets "not found".
    link = get_object_or_404(CandidateLink, slug=slug, owner=request.user)
    if request.method == "POST":
        link.delete()
        messages.success(request, "The link has been deleted. It will no longer work.")
        return redirect("accounts:my_links")
    share_url = request.build_absolute_uri(link.get_absolute_url())
    return render(request, "accounts/delete_link.html", {"link": link, "share_url": share_url})


class ConfirmPasswordForm(forms.Form):
    password = forms.CharField(
        label="Enter your password to confirm",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        error_messages={"required": "Enter your password to confirm."},
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError("That password is incorrect.")
        return password


@login_required
def delete_account(request):
    if request.method == "POST":
        form = ConfirmPasswordForm(request.user, request.POST)
        if form.is_valid():
            user = request.user
            logout(request)
            user.delete()  # also deletes the user's links
            messages.success(request, "Your account and all your links have been deleted.")
            return redirect("core:home")
    else:
        form = ConfirmPasswordForm(request.user)
    link_count = request.user.candidate_links.count()
    return render(request, "accounts/delete_account.html", {"form": form, "link_count": link_count})
