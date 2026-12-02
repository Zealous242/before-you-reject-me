from django.test import TestCase
from django.urls import reverse

from .models import CandidateLink, Concern, GuideCharacter


class JourneyTests(TestCase):
    fixtures = ["content"]

    def test_all_journey_pages_load(self):
        for name in ["home", "concerns", "fair_recruitment", "next_steps", "create_link"]:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(f"core:{name}")).status_code, 200)

    def test_six_concerns_listed(self):
        response = self.client.get(reverse("core:concerns"))
        self.assertEqual(len(response.context["concerns"]), 6)
        self.assertContains(response, "What are JAWS, NVDA and ZoomText?")

    def test_concern_detail_and_next_navigation(self):
        first = Concern.objects.order_by("order").first()
        response = self.client.get(first.get_absolute_url())
        self.assertContains(response, first.question)
        self.assertEqual(response.context["position"], 1)
        self.assertEqual(response.context["next_concern"].order, 2)

    def test_last_concern_links_to_fair_recruitment(self):
        last = Concern.objects.order_by("order").last()
        response = self.client.get(last.get_absolute_url())
        self.assertIsNone(response.context["next_concern"])
        self.assertContains(response, reverse("core:fair_recruitment"))

    def test_unknown_or_unpublished_concern_is_404(self):
        self.assertEqual(self.client.get("/concerns/does-not-exist/").status_code, 404)
        concern = Concern.objects.first()
        concern.is_published = False
        concern.save()
        self.assertEqual(self.client.get(concern.get_absolute_url()).status_code, 404)

    def test_viewed_concerns_are_tracked(self):
        concern = Concern.objects.first()
        self.client.get(concern.get_absolute_url())
        response = self.client.get(reverse("core:concerns"))
        self.assertIn(concern.slug, response.context["viewed"])
        self.assertContains(response, "You've looked at 1 of 6 questions.")

    def test_progress_marks_current_step(self):
        response = self.client.get(reverse("core:fair_recruitment"))
        self.assertContains(response, "Step 3 of 4")
        self.assertContains(response, 'aria-current="step"', count=1)

    def test_fair_recruitment_key_message(self):
        response = self.client.get(reverse("core:fair_recruitment"))
        self.assertContains(response, "Don't let assumptions about sight loss make the decision for you.")


class CandidateLinkTests(TestCase):
    fixtures = ["content"]

    def test_default_guide_shown_without_link(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.context["guide"].slug, "olly-otter")

    def test_candidate_link_sets_guide_and_counts_open(self):
        fox = GuideCharacter.objects.get(slug="fern-fox")
        link = CandidateLink.objects.create(guide=fox)
        response = self.client.get(link.get_absolute_url())
        self.assertRedirects(response, reverse("core:home"))
        self.assertEqual(self.client.get(reverse("core:home")).context["guide"], fox)
        link.refresh_from_db()
        self.assertEqual(link.open_count, 1)

    def test_create_link_flow(self):
        robot = GuideCharacter.objects.get(slug="bolt-robot")
        response = self.client.post(reverse("core:create_link"), {"guide": robot.pk})
        link = CandidateLink.objects.get()
        self.assertEqual(link.guide, robot)
        self.assertRedirects(response, reverse("core:link_created", args=[link.slug]))
        result = self.client.get(response.url)
        self.assertContains(result, f"/r/{link.slug}/")

    def test_create_link_requires_a_guide(self):
        response = self.client.post(reverse("core:create_link"), {})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please choose a guide.")
        self.assertFalse(CandidateLink.objects.exists())

    def test_unknown_link_is_404(self):
        self.assertEqual(self.client.get("/r/nope/").status_code, 404)
