import re
from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from .models import CandidateLink, Concern, GuideCharacter, Resource


class JourneyTests(TestCase):
    fixtures = ["content"]

    def test_all_journey_pages_load(self):
        for name in ["home", "concerns", "fair_recruitment", "next_steps", "final_reflection", "create_link"]:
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
        self.assertContains(response, "<strong data-explore-count>1</strong> of 6")

    def test_progress_marks_current_step(self):
        response = self.client.get(reverse("core:fair_recruitment"))
        self.assertContains(response, "Step 3 of 5")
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
        # Phones show "Step 2 of 5: Common questions" above the numbered circles
        self.assertContains(response, 'Step 2 of 5<span class="journey-progress__summary-label">: Common questions</span>')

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
        # The fuller overview is a section; the progress bar under the navigation is the landmark
        self.assertIn('<section class="home-section" aria-labelledby="journey-heading">', html)
        self.assertIn('<div class="journey-step__card" aria-current="step">', html)
        self.assertIn("You are here", html)
        for url, label in [("/concerns/", "Common questions"), ("/fair-recruitment/", "Fair recruitment"), ("/next-steps/", "Next steps")]:
            self.assertRegex(html, rf'<a class="journey-step__card" href="{url}">[\s\S]*?</span>{label}</span>')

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


class NavigationAndProgressTests(TestCase):
    """The navigation bar and the five-step progress indicator (core/journey.py)."""

    fixtures = ["content"]
    STEPS = [
        ("core:home", "Welcome"),
        ("core:concerns", "Common questions"),
        ("core:fair_recruitment", "Fair recruitment"),
        ("core:next_steps", "Next steps"),
        ("core:final_reflection", "Final reflection"),
    ]

    def progress(self, html):
        start = html.index('<nav class="journey-progress" aria-label="Your progress">')
        return html[start:html.index("</nav>", start)]

    def test_journey_steps_are_defined_once_in_order(self):
        from core.journey import JOURNEY_STEPS

        self.assertEqual([(name, label) for name, label, _ in JOURNEY_STEPS], self.STEPS)

    def test_navigation_marks_the_current_step(self):
        for number, (url_name, label) in enumerate(self.STEPS, start=1):
            with self.subTest(page=label):
                html = self.client.get(reverse(url_name)).content.decode()
                nav = html[html.index('id="main-nav"'):html.index('aria-label="Your account"')]
                self.assertIn(f'<a class="nav-link" href="{reverse(url_name)}" aria-current="page">{label}</a>', nav)
                self.assertEqual(nav.count("aria-current"), 1)
                # Every step link is present on every page
                for other_name, other_label in self.STEPS:
                    self.assertIn(f'href="{reverse(other_name)}"', nav)

    def test_answer_page_marks_common_questions_as_current_step(self):
        concern = Concern.objects.first()
        html = self.client.get(concern.get_absolute_url()).content.decode()
        self.assertIn('href="/concerns/" aria-current="true">Common questions</a>', html)
        self.assertIn("Step 2 of 5", html)

    def test_progress_states_on_each_step(self):
        expected = {
            1: ["current", "upcoming", "upcoming", "upcoming", "upcoming"],
            2: ["previous", "current", "upcoming", "upcoming", "upcoming"],
            3: ["previous", "previous", "current", "upcoming", "upcoming"],
            4: ["previous", "previous", "previous", "current", "upcoming"],
            5: ["previous", "previous", "previous", "previous", "current"],
        }
        for number, (url_name, label) in enumerate(self.STEPS, start=1):
            with self.subTest(page=label):
                progress = self.progress(self.client.get(reverse(url_name)).content.decode())
                self.assertIn(f"Step {number} of 5", progress)
                self.assertEqual(re.findall(r'journey-progress__item is-(\w+)', progress), expected[number])
                self.assertEqual(progress.count('aria-current="step"'), 1)
                # Not colour alone: screen readers hear the state too
                self.assertEqual(progress.count("(earlier step)"), number - 1)
                self.assertEqual(progress.count("(coming up)"), 5 - number)
                # Every step stays a link, so earlier (and later) steps can be revisited
                self.assertEqual(progress.count('class="journey-progress__link"'), 5)
                # No completion claims: the app doesn't track completion
                self.assertNotIn("complete", progress.lower())

    def test_progress_only_on_journey_pages(self):
        for url in [reverse("assistant:chat_page"), reverse("core:create_link"), reverse("accounts:login")]:
            with self.subTest(url=url):
                self.assertNotContains(self.client.get(url), 'class="journey-progress"')
        response = self.client.get("/no-such-page/")
        self.assertNotContains(response, 'class="journey-progress"', status_code=404)

    def test_progress_sits_under_the_navigation_not_in_main(self):
        html = self.client.get(reverse("core:fair_recruitment")).content.decode()
        self.assertLess(html.index("</header>"), html.index('class="journey-progress"'))
        self.assertLess(html.index('class="journey-progress"'), html.index('<main id="main-content"'))


class CommonQuestionsPageTests(TestCase):
    """The question cards open their answers in place (Bootstrap collapse)."""

    fixtures = ["content"]

    def setUp(self):
        self.response = self.client.get(reverse("core:concerns"))
        self.html = self.response.content.decode()

    def test_intro_and_page_class(self):
        self.assertContains(self.response, "<h1 id=\"questions-title\" class=\"page-intro__title\">Common questions about sight loss and employment</h1>", html=False)
        self.assertContains(self.response, 'class="page-concerns"')
        self.assertContains(self.response, "Not sure where to start?")

    def test_every_question_is_an_accessible_toggle(self):
        for concern in Concern.objects.filter(is_published=True):
            with self.subTest(slug=concern.slug):
                self.assertRegex(
                    self.html,
                    rf'data-bs-target="#answer-{concern.slug}"\s+aria-expanded="false" aria-controls="answer-{concern.slug}"',
                )
                self.assertIn(f'<div class="collapse question-card__panel" id="answer-{concern.slug}">', self.html)
        self.assertEqual(self.html.count('class="question-card__toggle collapsed"'), 6)

    def test_answers_are_on_the_page_unchanged(self):
        for concern in Concern.objects.filter(is_published=True):
            for para in concern.answer_paragraphs + concern.detail_paragraphs:
                with self.subTest(slug=concern.slug):
                    self.assertIn(escape(para), self.html)

    def test_ask_the_guide_about_each_question(self):
        self.assertContains(self.response, 'data-chat-prefill="Tell me more about this question: What about health and safety?"')
        self.assertContains(self.response, 'href="/assistant/?q=What%20about%20health%20and%20safety%3F"')
        self.assertEqual(self.html.count("Ask Olly about this"), 6)

    def test_opened_count_and_badges(self):
        self.assertIn("Questions you've opened: <strong data-explore-count>0</strong> of 6", self.html.replace("&#x27;", "'"))
        self.client.get(reverse("core:concern_detail", args=["health-and-safety"]))
        html = self.client.get(reverse("core:concerns")).content.decode().replace("&#x27;", "'")
        self.assertIn("<strong data-explore-count>1</strong> of 6", html)
        self.assertIn('id="question-health-and-safety" data-explore-item="health-and-safety"', html)
        self.assertIn('question-card is-opened', html)

    def test_next_step_goes_to_fair_recruitment(self):
        self.assertContains(self.response, "Ready to challenge your assumptions?")
        self.assertRegex(self.html, r'<a class="btn btn-accent btn-lg" href="/fair-recruitment/">Explore Fair Recruitment')

    def test_films_link_only_where_there_are_films(self):
        self.assertEqual(self.html.count("See films of people at work"), 2)


class FairRecruitmentPageTests(TestCase):
    """The optional reflection exercise on the Fair recruitment page."""

    fixtures = ["content"]

    def setUp(self):
        from .reflection import REFLECTIONS

        self.reflections = REFLECTIONS
        self.response = self.client.get(reverse("core:fair_recruitment"))
        self.html = self.response.content.decode()

    def test_the_three_original_questions_are_kept(self):
        self.assertEqual(len(self.reflections), 3)
        for question in [
            "Does the candidate meet the essential criteria for the role?",
            "Is any doubt I have based on evidence, or on an assumption about sight loss?",
            "Is there something I should ask the candidate, rather than guess?",
        ]:
            self.assertIn(escape(question), self.html)

    def test_intro(self):
        self.assertContains(self.response, "Pause. Reflect. Recruit fairly.")
        self.assertContains(self.response, 'class="page-fair"')

    def test_each_card_is_an_accessible_toggle(self):
        for r in self.reflections:
            with self.subTest(slug=r["slug"]):
                self.assertRegex(
                    self.html,
                    rf'data-bs-target="#reflect-{r["slug"]}-panel"\s+aria-expanded="false" aria-controls="reflect-{r["slug"]}-panel"',
                )

    def test_every_choice_has_a_label_and_feedback(self):
        for r in self.reflections:
            self.assertIn(f"<legend", self.html)
            for value, label, feedback in r["options"]:
                with self.subTest(slug=r["slug"], value=value):
                    input_id = f'reflect-{r["slug"]}-{value}'
                    self.assertIn(f'id="{input_id}" value="{value}"', self.html)
                    self.assertIn(f'<label class="reflect-choice__label" for="{input_id}">{escape(label)}</label>', self.html)
                    self.assertIn(f'data-feedback="{value}">{escape(feedback)}</p>', self.html)
        # The feedback areas are live regions that start empty
        self.assertEqual(self.html.count('<div class="reflect-feedback" data-reflect-feedback aria-live="polite"></div>'), 3)

    def test_choices_are_optional_and_not_judgemental(self):
        self.assertNotIn("required", re.sub(r"requirements?", "", self.html.split('class="reflection"')[1].split("</section>")[0]))
        text = " ".join(f for r in self.reflections for _, _, f in r["options"]).lower()
        for word in ["wrong", "should be ashamed", "discriminat", "illegal"]:
            self.assertNotIn(word, text)

    def test_progress_and_ask_the_guide(self):
        self.assertIn("Reflection progress: <strong data-reflect-count>0</strong> of 3 questions explored", self.html)
        self.assertEqual(self.html.count("Not explored yet"), 3)
        self.assertEqual(self.html.count("Ask Olly about this"), 3)
        self.assertIn('href="/assistant/?q=Does%20the%20candidate%20meet%20the%20essential%20criteria%20for%20the%20role%3F"', self.html)

    def test_learning_points_and_next_steps(self):
        for title in ["Assess skills, not assumptions", "Consider reasonable adjustments", "Ask, don&#x27;t assume", "Focus on potential"]:
            self.assertIn(title.replace("&#x27;", "'"), self.html.replace("&#x27;", "'"))
        self.assertContains(self.response, "Before making your next recruitment decision…")
        self.assertRegex(self.html, r'<a class="btn btn-accent btn-lg" href="/next-steps/">Continue to Next Steps')


class NextStepsPageTests(TestCase):
    """Practical actions, checklist and closing reflection on Next steps."""

    fixtures = ["content"]

    def setUp(self):
        from .actions import INCLUSIVE_ACTIONS, RECRUITMENT_CHECKLIST

        self.actions = INCLUSIVE_ACTIONS
        self.checklist = RECRUITMENT_CHECKLIST
        self.response = self.client.get(reverse("core:next_steps"))
        self.html = self.response.content.decode()

    def test_intro_and_original_content_kept(self):
        self.assertContains(self.response, "Turn understanding into action.")
        self.assertContains(self.response, 'class="page-next"')
        for text in [
            "See blind and partially sighted people at work",
            "https://www.gov.uk/access-to-work",
            "https://www.rnib.org.uk/",
            "https://www.guidedogs.org.uk/",
            "Taking a few minutes to learn helps make recruitment fairer.",
        ]:
            self.assertContains(self.response, text)

    def test_four_action_cards_open_accessibly(self):
        self.assertContains(self.response, "Four ways to make recruitment more inclusive")
        self.assertEqual(len(self.actions), 4)
        for action in self.actions:
            with self.subTest(slug=action["slug"]):
                self.assertIn(escape(action["title"]), self.html)
                self.assertRegex(
                    self.html,
                    rf'data-bs-target="#action-{action["slug"]}-more"\s+aria-expanded="false" aria-controls="action-{action["slug"]}-more"',
                )
                self.assertIn(f'data-explore-item="{action["slug"]}"', self.html)
                for item in action["suggestions"]:
                    self.assertIn(escape(item), self.html)
        self.assertIn("Actions explored: <strong data-explore-count>0</strong> of 4", self.html)
        self.assertEqual(self.html.count("Ask Olly about this"), 4)

    def test_checklist_items_have_labels(self):
        self.assertEqual(len(self.checklist), 8)
        for n, item in enumerate(self.checklist, start=1):
            with self.subTest(item=item):
                self.assertIn(f'<input class="checklist__input" type="checkbox" id="check-{n}"', self.html)
                self.assertIn(f'<label class="checklist__label" for="check-{n}">{escape(item)}</label>', self.html)
        self.assertIn("Items ticked: <strong data-checklist-count>0</strong> of 8", self.html)
        self.assertContains(self.response, "not a legal compliance assessment")

    def test_ask_the_guide_with_a_starter_question(self):
        self.assertContains(self.response, "Need a little guidance? Ask Olly.")
        self.assertContains(
            self.response,
            "data-chat-prefill=\"I'm reviewing how to make my recruitment process more inclusive. Can you suggest some practical improvements I could introduce?\"",
        )
        self.assertContains(self.response, "Ask Olly a question")

    def test_closing_leads_on_to_final_reflection(self):
        self.assertContains(self.response, "A fairer opportunity starts with you.")
        # The "one change" note moved to the Final reflection page
        self.assertNotIn("<textarea", self.html.split("<main")[1].split("</main>")[0])

    def test_final_navigation(self):
        closing = self.html.split('class="closing__actions"')[1]
        self.assertIn('href="/fair-recruitment/"', closing)
        self.assertIn('href="/final-reflection/"', closing)
        self.assertIn("Continue to Final reflection", closing)


class FinalReflectionPageTests(TestCase):
    """Step 5: optional reflections and action plan, kept in the browser only."""

    fixtures = ["content"]

    def setUp(self):
        from .final_reflection import ACTION_PLAN_FIELDS, FINAL_QUESTIONS

        self.questions = FINAL_QUESTIONS
        self.plan_fields = ACTION_PLAN_FIELDS
        self.response = self.client.get(reverse("core:final_reflection"))
        self.html = self.response.content.decode()

    def test_page_loads_as_step_five(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertContains(self.response, 'class="page-final"')
        self.assertContains(self.response, "What will you do differently?")
        self.assertIn("Step 5 of 5", self.html)

    def test_three_questions_with_labelled_optional_text_boxes(self):
        self.assertEqual(len(self.questions), 3)
        for q in self.questions:
            with self.subTest(slug=q["slug"]):
                self.assertIn(escape(q["question"]), self.html)
                self.assertIn(escape(q["guidance"]), self.html)
                self.assertIn(f'<label class="final-field__label" id="fq-{q["slug"]}-label" for="fq-{q["slug"]}">', self.html)
                self.assertIn(f'id="fq-{q["slug"]}"', self.html)
                self.assertIn(f'aria-describedby="fq-{q["slug"]}-guidance privacy-note"', self.html)
        self.assertEqual(self.html.count("(optional)"), 6)
        self.assertNotIn(" required", self.html.split("data-final-reflection")[1].split("</main>")[0])

    def test_action_plan_fields(self):
        self.assertContains(self.response, "Make a commitment to change")
        for field in self.plan_fields:
            with self.subTest(slug=field["slug"]):
                self.assertIn(f'<label class="final-field__label" for="plan-{field["slug"]}">{escape(field["label"])}', self.html)
                self.assertIn(f'aria-describedby="plan-{field["slug"]}-hint"', self.html)
        # Print and download need JavaScript, so they start hidden
        self.assertIn('data-plan-tools hidden', self.html)

    def test_nothing_is_submitted_to_the_server(self):
        page = self.html.split("data-final-reflection")[1].split("</main>")[0]
        self.assertNotIn("<form", page)
        self.assertEqual(page.count("<textarea"), 6)
        self.assertNotRegex(page, r"<textarea[^>]*\sname=")
        self.assertContains(self.response, "it isn't sent or saved anywhere")

    def test_journey_summary_links_and_current_stage(self):
        explored = self.html.split('id="explored-heading"')[1].split("</section>")[0]
        for url in ["/concerns/", "/fair-recruitment/", "/next-steps/"]:
            self.assertIn(f'href="{url}"', explored)
        self.assertIn('class="stage-card is-current" aria-current="step"', explored)

    def test_continue_with_the_guide_and_closing(self):
        self.assertContains(self.response, "Your learning doesn't have to stop here.")
        self.assertContains(self.response, "Continue the conversation with Olly")
        self.assertIn("data-chat-prefill=\"I've completed the inclusive recruitment learning journey", self.html)
        closing = self.html.split('class="closing__actions"')[1]
        self.assertIn('href="/"', closing)
        self.assertIn('href="/concerns/"', closing)
        self.assertIn("Continue exploring with Olly", closing)
        self.assertContains(self.response, "Thank you for taking the time to learn.")
