import re
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models import CandidateLink, GuideCharacter

User = get_user_model()
PASSWORD = "blue-otter-guide-42"


class AccountTestCase(TestCase):
    fixtures = ["content"]

    def setUp(self):
        cache.clear()  # sign-in failure counters live in the cache

    def make_user(self, email="sam@example.com"):
        return User.objects.create_user(username=email, email=email, password=PASSWORD)

    def register(self, email="Sam@Example.com", password=PASSWORD, confirm=None, **extra):
        data = {"email": email, "password1": password, "password2": confirm or password, **extra}
        return self.client.post(reverse("accounts:register"), data)


class RegisterTests(AccountTestCase):
    def test_register_creates_account_and_signs_in(self):
        response = self.register()
        # Don't let assertRedirects load the page: that would use up the message.
        self.assertRedirects(response, reverse("accounts:my_links"), fetch_redirect_response=False)
        user = User.objects.get()
        self.assertEqual(user.username, "sam@example.com")  # lower-cased, used to sign in
        self.assertEqual(user.email, "sam@example.com")
        page = self.client.get(response.url)
        self.assertEqual(page.context["user"], user)
        self.assertContains(page, "Your account has been created")

    def test_duplicate_email_rejected_case_insensitively(self):
        self.make_user("sam@example.com")
        response = self.register(email="SAM@example.com")
        self.assertContains(response, "An account with this email address already exists")
        self.assertEqual(User.objects.count(), 1)

    def test_password_rules(self):
        cases = {
            "short": ("abc", None),
            "mismatch": (PASSWORD, "something-else-99"),
            "numeric": ("1234567890123", None),
            "like email": ("sam@example.com", None),
        }
        for name, (password, confirm) in cases.items():
            with self.subTest(name):
                response = self.register(password=password, confirm=confirm)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "There is a problem")
        self.assertFalse(User.objects.exists())

    def test_errors_are_linked_to_fields(self):
        response = self.register(email="not-an-email")
        self.assertContains(response, 'aria-invalid="true"')
        self.assertContains(response, 'aria-describedby="id_email-error"')
        self.assertContains(response, 'href="#id_email"')

    def test_safe_next_is_followed_and_unsafe_next_ignored(self):
        response = self.register(next="/create-link/")
        self.assertRedirects(response, "/create-link/")
        self.client.logout()
        response = self.register(email="other@example.com", next="https://evil.example.com/")
        self.assertRedirects(response, reverse("accounts:my_links"))


class LoginTests(AccountTestCase):
    def sign_in(self, email="sam@example.com", password=PASSWORD):
        return self.client.post(reverse("accounts:login"), {"username": email, "password": password})

    def test_sign_in_with_email_any_case(self):
        self.make_user()
        response = self.sign_in(email="  SAM@example.com ")
        self.assertRedirects(response, reverse("accounts:my_links"))

    def test_wrong_password(self):
        self.make_user()
        response = self.sign_in(password="wrong-password")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The email address or password is incorrect")

    def test_lockout_after_repeated_failures(self):
        self.make_user()
        for _ in range(5):
            self.sign_in(password="wrong-password")
        response = self.sign_in()  # even the right password is refused while locked
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, "too many unsuccessful attempts", status_code=429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_success_resets_failure_count(self):
        self.make_user()
        for _ in range(4):
            self.sign_in(password="wrong-password")
        self.assertRedirects(self.sign_in(), reverse("accounts:my_links"))
        self.client.post(reverse("accounts:logout"))
        for _ in range(4):
            self.sign_in(password="wrong-password")
        self.assertRedirects(self.sign_in(), reverse("accounts:my_links"))

    def test_sign_out_requires_post(self):
        self.make_user()
        self.sign_in()
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("core:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_header_shows_account_links(self):
        self.assertContains(self.client.get(reverse("core:home")), "Sign in")
        self.make_user()
        self.sign_in()
        home = self.client.get(reverse("core:home"))
        self.assertContains(home, "Your links")
        self.assertContains(home, "Sign out")


class MyLinksTests(AccountTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()
        self.other = self.make_user("other@example.com")
        self.fox = GuideCharacter.objects.get(slug="fern-fox")

    def test_requires_sign_in(self):
        response = self.client.get(reverse("accounts:my_links"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('accounts:my_links')}")

    def test_link_created_while_signed_in_is_owned(self):
        self.client.force_login(self.user)
        self.client.post(reverse("core:create_link"), {"guide": self.fox.pk})
        link = CandidateLink.objects.get()
        self.assertEqual(link.owner, self.user)
        self.assertContains(self.client.get(reverse("accounts:my_links")), link.slug)

    def test_anonymous_links_still_work_without_owner(self):
        self.client.post(reverse("core:create_link"), {"guide": self.fox.pk})
        link = CandidateLink.objects.get()
        self.assertIsNone(link.owner)
        self.assertRedirects(self.client.get(link.get_absolute_url()), reverse("core:home"))

    def test_only_own_links_listed(self):
        mine = CandidateLink.objects.create(guide=self.fox, owner=self.user)
        theirs = CandidateLink.objects.create(guide=self.fox, owner=self.other)
        self.client.force_login(self.user)
        page = self.client.get(reverse("accounts:my_links"))
        self.assertContains(page, mine.slug)
        self.assertNotContains(page, theirs.slug)

    def test_open_count_not_shown(self):
        CandidateLink.objects.create(guide=self.fox, owner=self.user, open_count=7)
        self.client.force_login(self.user)
        page = self.client.get(reverse("accounts:my_links"))
        self.assertNotContains(page, "7 times")
        self.assertContains(page, "We don't show whether an employer has opened your link")

    def test_delete_own_link(self):
        link = CandidateLink.objects.create(guide=self.fox, owner=self.user)
        self.client.force_login(self.user)
        url = reverse("accounts:delete_link", args=[link.slug])
        self.assertContains(self.client.get(url), "Delete this link?")
        self.assertRedirects(self.client.post(url), reverse("accounts:my_links"))
        self.assertFalse(CandidateLink.objects.filter(pk=link.pk).exists())

    def test_cannot_delete_someone_elses_link(self):
        link = CandidateLink.objects.create(guide=self.fox, owner=self.other)
        self.client.force_login(self.user)
        url = reverse("accounts:delete_link", args=[link.slug])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(CandidateLink.objects.filter(pk=link.pk).exists())


class DeleteAccountTests(AccountTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()
        self.link = CandidateLink.objects.create(guide=GuideCharacter.objects.first(), owner=self.user)
        self.client.force_login(self.user)

    def test_wrong_password_keeps_account(self):
        response = self.client.post(reverse("accounts:delete_account"), {"password": "nope"})
        self.assertContains(response, "That password is incorrect")
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_deletes_account_and_links(self):
        response = self.client.post(reverse("accounts:delete_account"), {"password": PASSWORD})
        self.assertRedirects(response, reverse("core:home"), fetch_redirect_response=False)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(CandidateLink.objects.filter(pk=self.link.pk).exists())
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(self.client.get(reverse("core:home")), "Your account and all your links have been deleted")


class CreateTestUsersCommandTests(TestCase):
    fixtures = ["content"]
    env = {"TEST_USER_PASSWORD": "Unit-Test-Purple-Giraffe-91"}  # test value only, not the real one

    def run_command(self, *args):
        from io import StringIO
        from unittest import mock

        from django.core.management import call_command

        out = StringIO()
        with mock.patch.dict("os.environ", self.env):
            call_command("create_test_users", *args, stdout=out)
        return out.getvalue()

    def test_creates_three_employers_and_four_job_seekers(self):
        self.run_command()
        self.assertEqual(User.objects.filter(groups__name="Employer").count(), 3)
        self.assertEqual(User.objects.filter(groups__name="Job seeker").count(), 4)
        for user in User.objects.all():
            self.assertTrue(user.check_password(self.env["TEST_USER_PASSWORD"]))
            self.assertFalse(user.is_staff or user.is_superuser)
            self.assertTrue(user.email.endswith("@example.com"))

    def test_job_seekers_get_one_link_each_with_different_guides(self):
        self.run_command()
        seekers = User.objects.filter(groups__name="Job seeker")
        self.assertEqual(CandidateLink.objects.filter(owner__in=seekers).count(), 4)
        self.assertEqual(CandidateLink.objects.values("guide").distinct().count(), 4)
        self.assertFalse(CandidateLink.objects.filter(owner__groups__name="Employer").exists())

    def test_running_twice_does_not_duplicate(self):
        self.run_command()
        output = self.run_command()
        self.assertIn("Updated employer: employer1@example.com", output)
        self.assertEqual(User.objects.count(), 7)
        self.assertEqual(CandidateLink.objects.count(), 4)

    def test_delete_removes_accounts_and_links(self):
        self.run_command()
        self.run_command("--delete")
        self.assertFalse(User.objects.exists())
        self.assertFalse(CandidateLink.objects.exists())

    def test_requires_a_strong_password(self):
        from django.core.management.base import CommandError

        for value, message in [("", "Set TEST_USER_PASSWORD"), ("password", "too weak")]:
            with self.subTest(value=value):
                self.env = {"TEST_USER_PASSWORD": value}
                with self.assertRaisesMessage(CommandError, message):
                    self.run_command()
        self.assertFalse(User.objects.exists())


class PasswordEyeToggleTests(AccountTestCase):
    """Show/hide password eye button inside password fields."""

    def eye_buttons(self, html):
        return re.findall(r'<button type="button" class="password-toggle"[^>]*>', html)

    def test_sign_in_and_register_have_eye_button_per_password_field(self):
        cases = [(reverse("accounts:login"), ["id_password"]), (reverse("accounts:register"), ["id_password1", "id_password2"])]
        for url, field_ids in cases:
            with self.subTest(url=url):
                html = self.client.get(url).content.decode()
                buttons = self.eye_buttons(html)
                self.assertEqual(len(buttons), len(field_ids))
                for button, field_id in zip(buttons, field_ids):
                    self.assertIn(f'data-toggle-password="{field_id}"', button)
                    self.assertIn('aria-pressed="false"', button)
                    self.assertIn('aria-label="Show password"', button)
                    self.assertIn(" hidden", button)  # shown by JavaScript only

    def test_eye_icons_are_font_awesome_and_hidden_from_screen_readers(self):
        html = self.client.get(reverse("accounts:login")).content.decode()
        start = html.index('class="password-toggle"')
        button = html[start:html.index("</button>", start)]
        self.assertEqual(button.count('aria-hidden="true" focusable="false"'), 2)  # eye and eye-slash
        self.assertIn('class="password-toggle__show"', button)
        self.assertIn('class="password-toggle__hide"', button)

    def test_password_field_wrapped_with_button_inside(self):
        html = self.client.get(reverse("accounts:login")).content.decode()
        self.assertRegex(html, r'<div class="password-field">\s*<input type="password"[^>]*id="id_password"')

    def test_email_field_has_no_eye_button(self):
        html = self.client.get(reverse("accounts:login")).content.decode()
        self.assertNotIn('data-toggle-password="id_username"', html)


class AccountMenuTests(AccountTestCase):
    def test_signed_out_shows_sign_in_not_menu(self):
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn(">Sign in</a>", html)
        self.assertNotIn("account-menu__toggle", html)

    def test_signed_in_shows_username_menu(self):
        self.client.force_login(self.make_user("jobseeker9@example.com"))
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn('<span class="account-menu__name">jobseeker9</span><span class="visually-hidden">, account menu</span>', html)
        self.assertIn('data-bs-toggle="dropdown" aria-expanded="false"', html)
        self.assertIn('<span class="account-menu__who-email">jobseeker9@example.com</span>', html)
        for text in ["Your links", "Account settings", "Sign out"]:
            self.assertIn(text, html)
        # Without JavaScript the toggle still goes to the settings page
        self.assertRegex(html, r'class="nav-link dropdown-toggle account-menu__toggle" href="/accounts/settings/"')
        # Sign out stays a POST form
        self.assertRegex(html, r'<form method="post" action="/accounts/sign-out/">')

    def test_email_name_filter(self):
        from accounts.templatetags.account_tags import email_name

        self.assertEqual(email_name("sam.jones@example.com"), "sam.jones")
        self.assertEqual(email_name(""), "")
        self.assertEqual(email_name(None), "")


class AccountSettingsTests(AccountTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()
        self.client.force_login(self.user)
        self.url = reverse("accounts:settings")

    def test_requires_sign_in(self):
        self.client.logout()
        self.assertRedirects(self.client.get(self.url), f"{reverse('accounts:login')}?next={self.url}")

    def test_page_shows_all_sections(self):
        html = self.client.get(self.url).content.decode()
        for text in ["Account settings", "Email address", "Password", "Delete your account", "Sign out"]:
            self.assertIn(text, html)
        self.assertEqual(html.count('class="password-toggle"'), 4)  # every password box has the eye

    def test_change_email(self):
        response = self.client.post(self.url, {"action": "email", "new_email": "New.Address@Example.com", "current_password": PASSWORD})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertEqual((self.user.username, self.user.email), ("new.address@example.com", "new.address@example.com"))
        self.client.logout()
        signed_in = self.client.post(reverse("accounts:login"), {"username": "new.address@example.com", "password": PASSWORD})
        self.assertRedirects(signed_in, reverse("accounts:my_links"))

    def test_change_email_errors(self):
        self.make_user("taken@example.com")
        cases = [
            ({"new_email": "fresh@example.com", "current_password": "wrong"}, "That password is incorrect"),
            ({"new_email": "TAKEN@example.com", "current_password": PASSWORD}, "already exists"),
            ({"new_email": "sam@example.com", "current_password": PASSWORD}, "already your email address"),
            ({"new_email": "not-an-email", "current_password": PASSWORD}, "right format"),
        ]
        for data, message in cases:
            with self.subTest(message=message):
                response = self.client.post(self.url, {"action": "email", **data})
                self.assertContains(response, message)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "sam@example.com")

    def test_change_password_keeps_you_signed_in(self):
        response = self.client.post(self.url, {"action": "password", "old_password": PASSWORD,
                                                "new_password1": "green-hedgehog-guide-77", "new_password2": "green-hedgehog-guide-77"})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.assertEqual(self.client.get(self.url).status_code, 200)  # still signed in
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("green-hedgehog-guide-77"))

    def test_change_password_errors(self):
        cases = [
            ({"old_password": "wrong", "new_password1": "green-hedgehog-guide-77", "new_password2": "green-hedgehog-guide-77"}, "That password is incorrect"),
            ({"old_password": PASSWORD, "new_password1": "green-hedgehog-guide-77", "new_password2": "different-one-99"}, "There is a problem"),
            ({"old_password": PASSWORD, "new_password1": "short", "new_password2": "short"}, "There is a problem"),
        ]
        for data, message in cases:
            with self.subTest(data=data["new_password1"]):
                self.assertContains(self.client.post(self.url, {"action": "password", **data}), message)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))


def make_image(fmt="PNG", size=(400, 300), colour=(200, 30, 30)):
    import io

    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", size, colour).save(buffer, fmt)
    return SimpleUploadedFile(f"me.{fmt.lower()}", buffer.getvalue(), content_type=f"image/{fmt.lower()}")


class ProfilePictureTests(AccountTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user("jobseeker9@example.com")
        self.client.force_login(self.user)
        self.url = reverse("accounts:settings")

    def profile(self):
        from accounts.models import Profile

        return Profile.objects.get(user=self.user)

    def save_avatar(self, **data):
        return self.client.post(self.url, {"action": "avatar", **data})

    def test_default_is_first_letter_on_blue_without_saving(self):
        from accounts.models import Profile

        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn('<span class="avatar__initial">J</span>', html)
        self.assertIn("--avatar-bg: #1558b0; --avatar-fg: #ffffff", html)
        self.assertRegex(html, r'<span class="avatar avatar--sm"[^>]*aria-hidden="true"')  # decorative
        self.assertFalse(Profile.objects.exists())  # viewing pages never writes

    def test_menu_links_to_profile_picture(self):
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn('href="/accounts/settings/#avatar-heading"', html)
        self.assertIn("Change profile picture", html)

    def test_settings_shows_choices_and_preview(self):
        html = self.client.get(self.url).content.decode()
        self.assertIn('id="avatar-heading"', html)
        self.assertIn("Letter J", html)
        for name in ["Cat", "Dog", "Rocket", "Blue", "Yellow", "Custom colour", "Preview", "Upload a photo"]:
            self.assertIn(name, html)
        self.assertNotRegex(html, r'name="avatar" value="photo"')  # no photo uploaded yet
        self.assertNotIn("Remove your photo", html)

    def test_choose_icon_and_preset_colour(self):
        response = self.save_avatar(avatar="cat", colour="#0f766e")
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.assertEqual((self.profile().avatar, self.profile().avatar_colour), ("cat", "#0f766e"))
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn('data-avatar-style="cat"', html)
        self.assertIn("--avatar-bg: #0f766e; --avatar-fg: #ffffff", html)

    def test_light_colours_get_dark_text(self):
        self.save_avatar(avatar="initial", colour="#fde68a")
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn("--avatar-bg: #fde68a; --avatar-fg: #0b1626", html)

    def test_custom_colour(self):
        self.save_avatar(avatar="star", colour="custom", custom_colour="#FF00AA")
        self.assertEqual(self.profile().avatar_colour, "#ff00aa")
        html = self.client.get(self.url).content.decode()
        self.assertRegex(html, r'value="custom"\s+id="[^"]+"\s+checked')

    def test_invalid_choices_are_rejected(self):
        cases = [
            ({"avatar": "photo", "colour": "#1558b0"}, "Choose one of the pictures shown"),  # no photo yet
            ({"avatar": "cat", "colour": "#123456"}, "Choose one of the colours shown"),
            ({"avatar": "cat", "colour": "custom", "custom_colour": "red; background:url(x)"}, "Choose your custom colour"),
            ({"colour": "#1558b0"}, "Choose a picture"),
        ]
        for data, message in cases:
            with self.subTest(message=message):
                response = self.save_avatar(**data)
                self.assertContains(response, message)
                self.assertContains(response, "There is a problem")

    def test_every_preset_colour_is_readable(self):
        from accounts.models import AVATAR_COLOURS, contrast_ratio, text_colour_for

        for colour, name in AVATAR_COLOURS:
            with self.subTest(name=name):
                self.assertGreaterEqual(contrast_ratio(colour, text_colour_for(colour)), 5)

    def test_upload_photo_is_cropped_and_only_shown_to_owner(self):
        from PIL import Image
        import io

        response = self.client.post(self.url, {"action": "photo", "photo": make_image("JPEG")})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        profile = self.profile()
        self.assertEqual(profile.avatar, "photo")
        with Image.open(io.BytesIO(bytes(profile.photo))) as image:
            self.assertEqual((image.format, image.size), ("WEBP", (256, 256)))

        html = self.client.get(reverse("core:home")).content.decode()
        self.assertRegex(html, r'<img class="avatar__photo" src="/accounts/settings/photo\.webp\?v=\d+" alt=""')
        photo = self.client.get(reverse("accounts:avatar_photo"))
        self.assertEqual((photo.status_code, photo["Content-Type"]), (200, "image/webp"))
        self.assertIn("private", photo["Cache-Control"])

        # Someone else signed in gets their own (none), never this one
        self.client.force_login(self.make_user("other@example.com"))
        self.assertEqual(self.client.get(reverse("accounts:avatar_photo")).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("accounts:avatar_photo")).status_code, 302)

    def test_bad_uploads(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from accounts import forms as account_forms

        not_image = SimpleUploadedFile("me.png", b"definitely not a picture", content_type="image/png")
        self.assertContains(self.client.post(self.url, {"action": "photo", "photo": not_image}), "isn&#x27;t a photo we can use")
        self.assertContains(self.client.post(self.url, {"action": "photo"}), "Choose a photo to upload")
        original = account_forms.PHOTO_MAX_BYTES
        account_forms.PHOTO_MAX_BYTES = 100
        try:
            self.assertContains(self.client.post(self.url, {"action": "photo", "photo": make_image()}), "too big")
        finally:
            account_forms.PHOTO_MAX_BYTES = original

    def test_remove_photo_goes_back_to_letter(self):
        self.client.post(self.url, {"action": "photo", "photo": make_image()})
        html = self.client.get(self.url).content.decode()
        self.assertRegex(html, r'name="avatar" value="photo"')
        self.assertIn("Remove your photo", html)
        self.client.post(self.url, {"action": "remove_photo"})
        profile = self.profile()
        self.assertEqual((profile.avatar, profile.has_photo), ("initial", False))
        self.assertEqual(self.client.get(reverse("accounts:avatar_photo")).status_code, 404)

    def test_deleting_account_deletes_profile(self):
        from accounts.models import Profile

        self.save_avatar(avatar="dog", colour="#b91c1c")
        self.client.post(reverse("accounts:delete_account"), {"password": PASSWORD})
        self.assertFalse(Profile.objects.exists())
