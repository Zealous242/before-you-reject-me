"""
Practical content for the Next steps page (step 4, the end of the journey).

- INCLUSIVE_ACTIONS: four ways to make recruitment more inclusive. Each card
  shows a summary and suggestions; "More guidance" opens a little more, with
  "Ask <guide> about this".
- RECRUITMENT_CHECKLIST: items an employer can tick while reviewing their
  process. Ticks stay in the browser tab only. It is a prompt for review, not
  a legal compliance assessment, and ticking everything doesn't guarantee an
  accessible process (the page says so).

Keep the text practical and plain, and avoid suggesting every blind or
partially sighted person needs the same thing.
"""

INCLUSIVE_ACTIONS = [
    {
        "slug": "accessible-adverts",
        "icon": "bullhorn",
        "title": "Make job adverts accessible",
        "summary": "Candidates can only apply for jobs they can find, read and apply for.",
        "suggestions": [
            "Use clear, straightforward language.",
            "Don't rely on images or visual formatting to communicate essential information.",
            "Make sure online application forms work with screen readers and keyboard navigation.",
            "Offer alternative application formats where appropriate.",
        ],
        "more": [
            "Publish adverts as accessible web pages or properly structured documents, with real "
            "headings and text rather than a scanned image or poster.",
            "Check the person specification: list only the criteria the job genuinely needs, and "
            "describe tasks rather than one way of doing them.",
            "Say how candidates can ask for adjustments or a different format, and who to contact.",
        ],
    },
    {
        "slug": "inclusive-interviews",
        "icon": "handshake",
        "title": "Make interviews inclusive",
        "summary": "A good interview lets every candidate show what they can do.",
        "suggestions": [
            "Ask candidates whether they need any adjustments before the interview.",
            "Provide interview information in an accessible format.",
            "Describe visual information or activities rather than assuming everyone can see them.",
            "Focus questions on the candidate's skills, experience and suitability for the role.",
        ],
        "more": [
            "Send clear directions to the venue, or joining instructions for online interviews, in "
            "good time and in an accessible format.",
            "If there's a test or presentation, tell the candidate what it involves in advance so "
            "they can say what would help.",
            "Introduce everyone on the panel by name and role, and say when someone joins or leaves.",
        ],
    },
    {
        "slug": "reasonable-adjustments",
        "icon": "universal-access",
        "title": "Consider reasonable adjustments",
        "summary": (
            "Reasonable adjustments remove barriers that could otherwise put a candidate at a "
            "disadvantage."
        ),
        "suggestions": [
            "Screen-reading software.",
            "Screen magnification.",
            "Accessible digital documents.",
            "Flexible interview arrangements.",
            "Alternative ways of completing assessments.",
        ],
        "more": [
            "Discuss adjustments with the individual. Blind and partially sighted people don't all "
            "have the same requirements, and the candidate is usually the best person to say what "
            "works for them.",
            "Many adjustments are simple and low cost. Access to Work may help with practical and "
            "financial support once someone has a job offer or is in work.",
        ],
    },
    {
        "slug": "inclusive-workplace",
        "icon": "building",
        "title": "Create an inclusive workplace",
        "summary": "Inclusion continues after the job offer, from the first day onwards.",
        "suggestions": [
            "Ask employees about their accessibility requirements.",
            "Make sure workplace software and digital systems are accessible.",
            "Make important workplace information available in accessible formats.",
            "Review accessibility regularly and involve employees in improvements.",
        ],
        "more": [
            "Plan the first days with the new starter: equipment, software set-up, a tour of the "
            "building and routes, and who to ask for help.",
            "When you buy or update software, check it works with screen readers and magnification, "
            "and include accessibility in the decision.",
        ],
    },
]

RECRUITMENT_CHECKLIST = [
    "Job advertisements are available in accessible formats.",
    "Online application forms are accessible.",
    "Candidates are asked whether they require interview adjustments.",
    "Interview materials are provided in accessible formats.",
    "Assessments focus on essential job requirements.",
    "Reasonable adjustments are considered where appropriate.",
    "Candidates are assessed on their individual skills and experience.",
    "Feedback and recruitment communications are accessible.",
]
