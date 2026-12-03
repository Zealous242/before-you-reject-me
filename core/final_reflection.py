"""
Content for the Final reflection page (step 5, the end of the journey).

- FINAL_QUESTIONS: three questions to reflect on, each with a little guidance
  and an optional text box.
- ACTION_PLAN_FIELDS: the personal action plan ("One thing I have learned",
  and so on).

Everything people write stays in their browser tab (sessionStorage) so it
survives moving around the page, and is cleared when the tab is closed or
with "Clear what I've written". It is never sent to the server or stored in
the database. The action plan can be printed or downloaded as a text file,
both done in the browser (initFinalReflection in static/js/main.js).

Keep the tone encouraging and never judgemental.
"""

FINAL_QUESTIONS = [
    {
        "slug": "understanding",
        "icon": "lightbulb",
        "theme": "Understanding sight loss",
        "question": (
            "Has your understanding of how blind and partially sighted people experience "
            "recruitment changed?"
        ),
        "guidance": (
            "Think about anything new you've learned: how people use assistive technology such as "
            "screen readers and magnification, how accessible a typical application process is, "
            "or the different ways people with sight loss approach everyday tasks."
        ),
        "placeholder": "For example: I hadn't realised that…",
    },
    {
        "slug": "assumptions",
        "icon": "scale-balanced",
        "theme": "Challenging assumptions",
        "question": (
            "Have you identified any assumptions you might previously have made about candidates "
            "with sight loss?"
        ),
        "guidance": (
            "Everyone makes assumptions sometimes. What matters is noticing them. Sight loss affects "
            "people in very different ways, so each candidate deserves to be assessed individually, "
            "on their own skills and experience, rather than on generalisations about what people "
            "with sight loss can do."
        ),
        "placeholder": "For example: I used to assume that…",
    },
    {
        "slug": "improving",
        "icon": "circle-check",
        "theme": "Improving recruitment",
        "question": "What is one change you could introduce to make your recruitment process more inclusive?",
        "guidance": (
            "Pick something realistic, such as making application forms work with screen readers, "
            "asking every candidate whether they need interview adjustments, or reviewing how "
            "candidates are assessed against the essential requirements of the role."
        ),
        "placeholder": "For example: I could start by…",
    },
]

ACTION_PLAN_FIELDS = [
    {
        "slug": "learned",
        "label": "One thing I have learned",
        "hint": "The most important thing you've taken from this guide.",
        "placeholder": "I learned that…",
    },
    {
        "slug": "improve",
        "label": "One thing I want to improve",
        "hint": "A part of your recruitment process that could be more inclusive.",
        "placeholder": "I want to improve…",
    },
    {
        "slug": "action",
        "label": "One action I will take",
        "hint": "A specific step, and when you'll take it if you can.",
        "placeholder": "I will take action by…",
    },
]
