"""Copy for the planned Pro offer and the five-question waitlist form.

The option codes (the first item of each pair) must match worker/src/survey.js and
landing/_src/offer.js; worker/test/offer.test.js checks the built page against both.
Prices are not here: each visitor sees one price arm, filled in by offer.js.
"""

PRO_NAME = "Late Pay Desk Pro"

HONEST_MESSAGE = ("Late Pay Desk Pro isn't available yet. Join the waitlist and we'll email you "
                  "when it is, at the price you saw.")

OFFER_INTRO = ("A hosted version is planned: your invoices, promises and reminders in one place, "
               "with nothing to install. These plans are planned and not live yet. Prices are in "
               "US dollars per month.")

TIERS = [
    {
        "id": "solo",
        "name": "Solo",
        "for": "For one freelancer",
        "features": [
            "Hosted reminder schedule and drafts for every client",
            "A dashboard of who owes you, how much, and who to chase today",
        ],
    },
    {
        "id": "pro",
        "name": "Pro",
        "for": "For freelancers with repeat clients",
        "features": [
            "Everything in Solo",
            "Client payment history: who pays late and who keeps their promises",
            "Branded reminder and notice letters with your name and logo",
        ],
    },
    {
        "id": "agency",
        "name": "Agency",
        "for": "For small studios and teams",
        "features": [
            "Everything in Pro",
            "Several people on one account",
            "CSV import from your invoicing tool",
        ],
    },
]

# (field name, question, [(code, label), ...])
QUESTIONS = [
    ("situation", "Which best describes your current situation?", [
        ("solo", "Solo freelancer or contractor"),
        ("agency", "Small agency or studio (2 to 10 people)"),
        ("bookkeeper", "Bookkeeper or assistant chasing invoices for clients"),
        ("small-business", "Small business owner, not freelance"),
        ("other", "Something else"),
    ]),
    ("outcome", "Which outcome do you want most?", [
        ("paid-faster", "Get paid faster"),
        ("less-awkward", "Less awkward chasing"),
        ("fewer-silent", "Fewer clients going silent"),
        ("small-claims-record", "A clear record if it goes to small claims"),
        ("other", "Something else"),
    ]),
    ("blocker", "What have you tried that didn't work, or what holds you back?", [
        ("manual-reminders", "Sending reminders by hand and losing track"),
        ("app-reminders", "Automatic reminders from my invoicing app, which clients ignore"),
        ("avoiding-it", "Avoiding it because chasing feels awkward"),
        ("collection-agency", "A collection agency, which felt too costly or too harsh"),
        ("nothing-yet", "Nothing yet"),
        ("other", "Something else"),
    ]),
    ("budget", "What budget are you happy to spend per month on a tool like this?", [
        ("free-only", "Nothing, free tools only"),
        ("under-10", "Under $10"),
        ("10-25", "$10 to $25"),
        ("25-50", "$25 to $50"),
        ("over-50", "More than $50"),
    ]),
]

NOTES_QUESTION = "Anything else we should know?"
NOTES_MAX = 500
ANGEL_QUESTION = "Are you an angel investor who would like to see the plan for this product?"
