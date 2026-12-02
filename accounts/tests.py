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
