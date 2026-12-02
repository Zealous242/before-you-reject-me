import re
from django.test import TestCase
from django.urls import reverse

from .models import CandidateLink, Concern, GuideCharacter, Resource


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

    def test_fair_recruitment_states_responsibilities_without_legal_advice(self):
        response = self.client.get(reverse("core:fair_recruitment"))
        self.assertContains(response, "legal and ethical responsibilities")
        self.assertContains(response, "legal duty to consider reasonable adjustments")
        self.assertContains(response, "not legal advice")


class ResourceTests(TestCase):
    fixtures = ["content"]

    def test_work_examples_on_how_would_they_do_this_job(self):
        response = self.client.get(reverse("core:concern_detail", args=["how-would-they-do-this-job"]))
        self.assertContains(response, "See people at work")
        self.assertContains(response, "https://www.pocklington.org.uk/employment/we-work/")
        self.assertContains(response, "video on Facebook")

    def test_jaws_answer_links_jaws_film_only(self):
        response = self.client.get(reverse("core:concern_detail", args=["jaws-nvda-zoomtext"]))
        self.assertContains(response, "Blind and Able")
        self.assertNotContains(response, "pocklington.org.uk/employment/we-work")

    def test_answers_without_resources_have_no_section(self):
        response = self.client.get(reverse("core:concern_detail", args=["health-and-safety"]))
        self.assertNotContains(response, "See people at work")

    def test_next_steps_lists_work_examples(self):
        response = self.client.get(reverse("core:next_steps"))
        self.assertContains(response, "See blind and partially sighted people at work")
        self.assertEqual(len(response.context["work_examples"]), 2)

    def test_unpublished_resource_is_hidden(self):
        Resource.objects.filter(pk=2).update(is_published=False)
        response = self.client.get(reverse("core:next_steps"))
        self.assertNotContains(response, "Blind and Able")
        response = self.client.get(reverse("core:concern_detail", args=["jaws-nvda-zoomtext"]))
        self.assertNotContains(response, "See people at work")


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


class QuickUIFixTests(TestCase):
    fixtures = ["content"]

    def test_branded_404_page(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Sorry, we can't find that page", status_code=404)
        self.assertContains(response, "If a job seeker sent you a link", status_code=404)
        self.assertContains(response, reverse("core:home"), status_code=404)

    def test_deleted_candidate_link_shows_branded_404(self):
        response = self.client.get("/r/deleted-link/")
        self.assertContains(response, "ask them for a new link", status_code=404)

    def test_500_page_renders_without_a_request(self):
        from django.template.loader import render_to_string

        html = render_to_string("500.html")
        self.assertIn("Sorry, something went wrong", html)
        self.assertIn(reverse("core:home"), html)

    def test_chat_button_only_on_employer_pages(self):
        self.assertContains(self.client.get(reverse("core:home")), "chat-fab")
        self.assertContains(self.client.get(reverse("core:concerns")), "chat-fab")
        for url in [reverse("core:create_link"), reverse("accounts:login"), reverse("accounts:register"), "/no-such-page/"]:
            with self.subTest(url=url):
                self.assertNotContains(self.client.get(url), "chat-fab", status_code=404 if url.startswith("/no-") else 200)

    def test_chat_button_label_available_to_screen_readers(self):
        self.assertContains(self.client.get(reverse("core:home")), '<span class="chat-fab__label">Ask Olly</span>', html=True)

    def test_progress_has_one_line_label_for_phones(self):
        response = self.client.get(reverse("core:concerns"))
        self.assertContains(response, ": Common questions</span>")
        self.assertContains(response, 'style="width: 50%"')

    def test_favicon_and_wording(self):
        self.assertContains(self.client.get(reverse("core:home")), 'rel="icon"')
        page = self.client.get(reverse("core:create_link"))
        self.assertContains(page, "For job seekers")
        self.assertNotContains(page, "For candidates")


class NextStepsCardTests(TestCase):
    fixtures = ["content"]

    def test_four_step_cards_in_a_real_list(self):
        response = self.client.get(reverse("core:next_steps"))
        self.assertContains(response, '<ol class="step-cards" role="list">')
        self.assertContains(response, 'class="step-card"', count=4)
        for title in ["Evaluate the candidate", "Consider reasonable adjustments", "Ask the candidate", "Offer an interview"]:
            self.assertContains(response, title)
        self.assertContains(response, "Employers have a legal duty to consider them.")


class ConcernIconTests(TestCase):
    fixtures = ["content"]

    def test_every_card_has_a_decorative_icon(self):
        response = self.client.get(reverse("core:concerns"))
        self.assertContains(response, 'class="concern-card__icon"', count=6)
        # Count only the icons inside the cards (the theme toggle has icons too)
        self.assertEqual(len(re.findall(r'class="concern-card__icon">\s*<svg class="icon" aria-hidden="true" focusable="false"', response.content.decode())), 6)

    def test_every_icon_choice_has_a_template(self):
        from django.template.loader import get_template

        for value, _label in Concern.ICON_CHOICES:
            if value:
                with self.subTest(icon=value):
                    get_template(f"icons/{value}.svg")

    def test_card_without_icon_still_renders(self):
        Concern.objects.filter(slug="health-and-safety").update(icon="")
        response = self.client.get(reverse("core:concerns"))
        self.assertContains(response, 'class="concern-card__icon"', count=5)
        self.assertContains(response, "What about health and safety?")


class DisplayOptionsTests(TestCase):
    fixtures = ["content"]

    def test_display_panel_on_every_page(self):
        for url in [reverse("core:home"), reverse("core:create_link"), reverse("accounts:login"), reverse("assistant:chat_page")]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'id="display-panel"')
                self.assertContains(response, 'aria-controls="display-panel"')

    def test_controls_hidden_until_javascript_and_grouped(self):
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertRegex(html, r'data-display-toggle aria-haspopup="dialog" aria-controls="display-panel" hidden')
        self.assertIn('<dialog class="display-dialog" id="display-panel" aria-labelledby="display-title"', html)
        self.assertIn('aria-label="Close display options"', html)
        self.assertIn("<legend>Text size</legend>", html)
        self.assertIn("<legend>Colours</legend>", html)
        self.assertEqual(html.count('data-display-option="size"'), 3)
        self.assertEqual(html.count('data-display-option="contrast"'), 2)

    def test_saved_choice_applied_before_page_draws(self):
        html = self.client.get(reverse("core:home")).content.decode()
        head = html.split("</head>")[0]
        self.assertIn('localStorage.getItem("byrm-display")', head)
        self.assertLess(head.index("byrm-display"), html.index("<body"))


class SelfHostedAssetsTests(TestCase):
    """Bootstrap and the font are served by the site, so it works without internet access."""

    fixtures = ["content"]

    def test_no_cdn_references(self):
        from django.template.loader import render_to_string

        for html in [self.client.get(reverse("core:home")).content.decode(), render_to_string("500.html")]:
            self.assertNotIn("cdn.jsdelivr", html)
            self.assertIn("vendor/bootstrap-5.3.3/bootstrap.min.css", html)

    def test_vendor_and_font_files_exist(self):
        from django.contrib.staticfiles import finders

        for path in [
            "vendor/bootstrap-5.3.3/bootstrap.min.css",
            "vendor/bootstrap-5.3.3/bootstrap.bundle.min.js",
            "fonts/atkinson-hyperlegible/latin-400-normal.woff2",
            "fonts/atkinson-hyperlegible/latin-700-normal.woff2",
            "fonts/atkinson-hyperlegible/latin-400-italic.woff2",
            "fonts/atkinson-hyperlegible/latin-700-italic.woff2",
            "fonts/atkinson-hyperlegible/LICENSE.txt",
        ]:
            with self.subTest(path=path):
                self.assertIsNotNone(finders.find(path))

    def test_stylesheet_uses_font_with_swap(self):
        from django.contrib.staticfiles import finders

        css = open(finders.find("css/styles.css"), encoding="utf-8").read()
        self.assertEqual(css.count('font-family: "Atkinson Hyperlegible";'), 4)
        self.assertEqual(css.count('font-family: "Nunito Sans";'), 2)  # homepage headings
        self.assertEqual(css.count("font-display: swap;"), 6)  # every face
        self.assertIn('font-family: "Atkinson Hyperlegible", system-ui', css)
        for weight in (700, 800):
            self.assertTrue(finders.find(f"fonts/nunito-sans/latin-{weight}-normal.woff2"))
        self.assertTrue(finders.find("fonts/nunito-sans/LICENSE.txt"))


class ThemeToggleTests(TestCase):
    fixtures = ["content"]

    def test_toggle_on_every_page_hidden_until_javascript(self):
        for url in [reverse("core:home"), reverse("core:create_link"), reverse("accounts:login"), reverse("assistant:chat_page")]:
            with self.subTest(url=url):
                html = self.client.get(url).content.decode()
                self.assertRegex(html, r'class="theme-toggle" data-theme-toggle aria-pressed="false" aria-keyshortcuts="T" hidden')

    def test_toggle_has_accessible_name_and_hidden_icons(self):
        html = self.client.get(reverse("core:home")).content.decode()
        start = html.index('class="theme-toggle"')
        button = html[start:html.index("</button>", start)]
        self.assertIn('<span class="visually-hidden">Dark mode</span>', button)
        self.assertEqual(button.count('aria-hidden="true" focusable="false"'), 2)  # moon and sun icons
        self.assertIn('data-theme-status', html)

    def test_theme_applied_before_page_draws(self):
        html = self.client.get(reverse("core:home")).content.decode()
        head = html.split("</head>")[0]
        self.assertIn('localStorage.getItem("byrm-theme")', head)
        self.assertIn("prefers-color-scheme: dark", head)
        self.assertLess(head.index("byrm-theme"), head.index("styles.css"))

    def test_shortcut_mentioned_in_display_options(self):
        self.assertContains(self.client.get(reverse("core:home")), "or press T.")

    def test_visible_t_key_badge_hidden_from_screen_readers(self):
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn('<kbd class="theme-toggle__key" aria-hidden="true" data-theme-key>T</kbd>', html)

    def test_shortcut_can_be_turned_off(self):
        # WCAG 2.1.4: single-character shortcuts must be possible to turn off
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn("<legend>Keyboard shortcut</legend>", html)
        self.assertIn('type="checkbox" id="display-shortcut" data-display-shortcut', html)
        head = html.split("</head>")[0]
        self.assertIn('d.shortcut === "off"', head)
        self.assertIn('c.add("shortcut-off")', head)

    def test_dark_theme_defined_in_stylesheet(self):
        from django.contrib.staticfiles import finders

        css = open(finders.find("css/styles.css"), encoding="utf-8").read()
        self.assertIn("html.theme-dark {", css)
        self.assertIn("html.high-contrast.theme-dark {", css)


class HomepageTests(TestCase):
    fixtures = ["content"]

    def get_home(self):
        return self.client.get(reverse("core:home")).content.decode()

    def test_hero_heading_and_buttons(self):
        html = self.get_home()
        self.assertIn("Look beyond sight loss.", html)
        self.assertIn("See the potential.", html)
        self.assertIn("A few minutes could change how you approach your next recruitment decision.", html)
        self.assertRegex(html, r'<a class="btn btn-primary btn-lg" href="/concerns/">\s*Start exploring')
        # "Ask" opens the existing chat (a link to the chat page without JavaScript)
        self.assertRegex(html, r'href="/assistant/" data-open-chat>\s*Ask Olly<span class="visually-hidden">, the AI guide</span>')
        self.assertIn("Chat with Olly", html)

    def test_uses_brand_palette_only_on_homepage(self):
        self.assertIn('<body class="page-home">', self.get_home())
        self.assertNotIn("page-home", self.client.get(reverse("core:concerns")).content.decode())

    def test_journey_overview_uses_the_real_steps(self):
        html = self.get_home()
        self.assertNotIn("journey-progress", html)  # replaced by the larger overview on this page
        self.assertIn('<div class="journey-step__card" aria-current="step">', html)
        self.assertIn("You are here", html)
        for url, label in [("/concerns/", "Common questions"), ("/fair-recruitment/", "Fair recruitment"), ("/next-steps/", "Next steps")]:
            self.assertRegex(html, rf'<a class="journey-step__card" href="{url}">[\s\S]*?</span>{label}</span>')
        # Other pages still have the small progress bar
        self.assertContains(self.client.get(reverse("core:concerns")), "journey-progress")

    def test_discover_cards_link_to_real_pages(self):
        html = self.get_home()
        for title in ["Understand sight loss", "Challenge assumptions", "Fair recruitment", "Workplace adjustments"]:
            self.assertIn(f'<h3 class="discover-card__title">{title}</h3>', html)
        for href in re.findall(r'class="discover-card__link" href="([^"]+)"', html):
            with self.subTest(href=href):
                self.assertEqual(self.client.get(href).status_code, 200)

    def test_guide_picture_described_once(self):
        html = self.get_home()
        self.assertIn('alt="Olly, a cheerful cartoon otter in a blue scarf, waving hello."', html)
        self.assertRegex(html, r'<div class="home-meet__art">\s*<img src="[^"]+otter\.svg" alt=""')

    def test_follows_the_job_seekers_chosen_guide(self):
        fox = GuideCharacter.objects.get(slug="fern-fox")
        self.client.get(CandidateLink.objects.create(guide=fox).get_absolute_url())
        html = self.get_home()
        self.assertIn("Ask Fern", html)
        self.assertIn("Meet Fern, your inclusive recruitment guide.", html)
        self.assertNotIn("Ask Olly", html.split('class="chat-fab')[0])
