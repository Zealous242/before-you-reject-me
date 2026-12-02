"""
Create (or remove) test accounts for trying out the site.

    python manage.py create_test_users            # create or update the accounts
    python manage.py create_test_users --delete   # remove them (and their links)

All accounts share one password, read from TEST_USER_PASSWORD in .env (never
hard-coded, never committed). Email addresses use example.com, a domain
reserved for testing, so they can never belong to real people.

Roles are recorded with Django groups ("Employer" / "Job seeker"). Each test
job seeker also gets one candidate link with a different guide, so "Your
links" has something to show.
"""

import os

from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import CandidateLink, GuideCharacter

EMPLOYER_GROUP = "Employer"
JOB_SEEKER_GROUP = "Job seeker"

TEST_USERS = [
    ("employer1@example.com", EMPLOYER_GROUP),
    ("employer2@example.com", EMPLOYER_GROUP),
    ("employer3@example.com", EMPLOYER_GROUP),
    ("jobseeker1@example.com", JOB_SEEKER_GROUP),
    ("jobseeker2@example.com", JOB_SEEKER_GROUP),
    ("jobseeker3@example.com", JOB_SEEKER_GROUP),
    ("jobseeker4@example.com", JOB_SEEKER_GROUP),
]


class Command(BaseCommand):
    help = "Create (or with --delete, remove) the test employer and job seeker accounts."

    def add_arguments(self, parser):
        parser.add_argument("--delete", action="store_true", help="Delete the test accounts and their links.")

    def handle(self, *args, **options):
        User = get_user_model()
        emails = [email for email, _ in TEST_USERS]

        if options["delete"]:
            deleted, _ = User.objects.filter(username__in=emails).delete()
            self.stdout.write(self.style.SUCCESS(f"Deleted the test accounts ({deleted} database rows including their links)."))
            return

        password = os.getenv("TEST_USER_PASSWORD", "")
        if not password:
            raise CommandError("Set TEST_USER_PASSWORD in .env first.")
        try:
            password_validation.validate_password(password)
        except ValidationError as exc:
            raise CommandError("TEST_USER_PASSWORD is too weak: " + " ".join(exc.messages))

        guides = list(GuideCharacter.objects.order_by("order", "pk"))

        with transaction.atomic():
            groups = {name: Group.objects.get_or_create(name=name)[0] for name in (EMPLOYER_GROUP, JOB_SEEKER_GROUP)}
            seeker_number = 0
            for email, role in TEST_USERS:
                user, created = User.objects.get_or_create(username=email, defaults={"email": email})
                user.email = email
                user.is_staff = False  # test accounts never get admin access
                user.is_superuser = False
                user.set_password(password)
                user.save()
                user.groups.set([groups[role]])

                link_note = ""
                if role == JOB_SEEKER_GROUP and guides:
                    guide = guides[seeker_number % len(guides)]
                    seeker_number += 1
                    if not user.candidate_links.exists():
                        CandidateLink.objects.create(owner=user, guide=guide)
                        link_note = f", with a link using {guide.name}"

                action = "Created" if created else "Updated"
                self.stdout.write(f"{action} {role.lower()}: {email}{link_note}")

        self.stdout.write(self.style.SUCCESS(
            f"{len(TEST_USERS)} test accounts ready. They all use the password in TEST_USER_PASSWORD (.env)."
        ))
