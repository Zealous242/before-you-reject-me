"""
The reflection exercise on the Fair recruitment page (step 3).

Three questions an employer can ask themselves before deciding. They are the
same three questions the page has always had; each now has a short "why it
matters", a little more to explore, optional answer choices and feedback for
each choice.

Writing guidelines for this text:
- Educational, never judgemental: no answer is "wrong" and nobody is told off.
- Don't suggest every job suits everyone, or that genuine job requirements
  should be ignored. Encourage an individual, evidence-based assessment and
  considering reasonable adjustments.
- General information only, not legal advice (the page says so).

Nothing the employer chooses is sent to the server: the page's JavaScript
keeps it in this browser tab only (sessionStorage, see initReflection in
static/js/main.js).
"""

REFLECTIONS = [
    {
        "slug": "essential-criteria",
        "icon": "work",
        "question": "Does the candidate meet the essential criteria for the role?",
        "why": (
            "Essential criteria are what the job genuinely needs. Comparing every candidate "
            "against the same criteria keeps your decision fair and consistent."
        ),
        "explore": [
            "Look at the person specification and separate the essential criteria from the "
            "desirable ones.",
            "Check whether each criterion describes the task itself (for example, \"produce "
            "accurate reports\") or one particular way of doing it (for example, \"read printed "
            "documents\"). Many tasks can be done in different ways, including with assistive "
            "technology.",
        ],
        "legend": "Does the candidate meet the essential criteria?",
        "options": [
            (
                "yes",
                "Yes",
                "Then they deserve the same opportunity as anyone else who meets the criteria, "
                "such as an interview or the next stage of your process. If you're unsure how they "
                "would do a particular task, you can ask them.",
            ),
            (
                "no",
                "No",
                "Not every candidate meets every essential requirement, whether or not they have "
                "sight loss. It's worth checking that the gap is a genuine requirement of the job, "
                "and not a description of one way of working that an adjustment or a different "
                "method could meet.",
            ),
            (
                "not-sure",
                "I'm not sure",
                "It can help to list the essential criteria and note the evidence from the "
                "application against each one. Where you're unsure how they'd do a task, that's a "
                "question to ask the candidate rather than a reason to reject them.",
            ),
        ],
    },
    {
        "slug": "evidence-or-assumption",
        "icon": "scale-balanced",
        "question": "Is any doubt I have based on evidence, or on an assumption about sight loss?",
        "why": (
            "Assumptions about what blind and partially sighted people can do are common, and "
            "often wrong. A fair decision rests on what you know about this candidate."
        ),
        "explore": [
            "Evidence comes from the candidate: their application, experience, qualifications, "
            "references and what they tell you.",
            "An assumption is a belief about sight loss in general, such as \"they wouldn't manage "
            "our computer systems\". People with the same eye condition can work in very different "
            "ways, so it's worth checking what's really behind a doubt.",
        ],
        "legend": "Is your doubt based on evidence or an assumption?",
        "options": [
            (
                "evidence",
                "Evidence about this candidate",
                "Then check that the evidence relates to the essential requirements of the role, "
                "and whether a reasonable adjustment could address it. If you're not certain, you "
                "can talk it through with the candidate.",
            ),
            (
                "assumption",
                "It may be an assumption",
                "Everyone makes assumptions sometimes, and noticing one is a good step. Try setting "
                "it aside and looking again at what the candidate has shown you. If there's a real "
                "question about how they'd do part of the job, ask them.",
            ),
            (
                "not-sure",
                "I'm not sure",
                "Consider whether the concern is based on the candidate's actual ability to perform "
                "the essential requirements of the role, or on assumptions about what someone with "
                "sight loss can do.",
            ),
        ],
    },
    {
        "slug": "ask-the-candidate",
        "icon": "comments",
        "question": "Is there something I should ask the candidate, rather than guess?",
        "why": (
            "The candidate is the expert on what works for them. Asking about their individual "
            "requirements is better than guessing, and it's part of considering reasonable "
            "adjustments."
        ),
        "explore": [
            "You could ask how they would approach a particular task, what would help at interview "
            "or in the role, and what equipment or software they already use.",
            "Keep the questions about the job and about what would help them do it well. Support "
            "such as Access to Work may help with the cost of adjustments.",
        ],
        "legend": "Is there something you should ask the candidate?",
        "options": [
            (
                "yes",
                "Yes",
                "Asking is often the quickest way to clear up uncertainty. Keep it focused on the "
                "job and on what would help the candidate do it well, and consider any reasonable "
                "adjustments they mention.",
            ),
            (
                "no",
                "No",
                "That's fine if you already have what you need. Before you decide, it may still be "
                "worth checking that the candidate has had the chance to discuss adjustments, as "
                "employers have a duty to consider reasonable adjustments.",
            ),
            (
                "not-sure",
                "I'm not sure",
                "If you're unsure how they'd manage a task, or what support might help, that's "
                "usually a sign to ask. A short, respectful conversation can replace a guess with "
                "real information.",
            ),
        ],
    },
]
