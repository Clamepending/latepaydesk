"""Copy for the free browser tools under /tools/. Pure data; landing/build.py renders it.

Rules (same as content.py): no em dashes, no invented statistics or testimonials,
no state or country late-fee figures, legal points stay general and hedged.
The tool logic lives in landing/_src/tools.js and mirrors src/latepaydesk/core.py.
"""

TOOLS_LEGAL_NOTE = (
    "These tools are general help with arithmetic and wording, not legal or tax advice. "
    "Rules on late fees, interest and debt collection differ by country and state. "
    "Charge only what your contract or invoice terms allow."
)

HUB = {
    "title": "Free Invoice Tools for Freelancers: Late Fee, Reminder Email, Follow-up Dates",
    "description": (
        "Free, no-signup tools for getting paid: a late fee calculator for invoices, a payment "
        "reminder email generator, and an invoice follow-up schedule with a calendar file. "
        "Runs in your browser."
    ),
    "h1": "Free tools for chasing unpaid invoices",
    "intro": [
        "Three small tools for the moment an invoice goes quiet. No sign-up, nothing to install, "
        "and nothing you type leaves your browser.",
    ],
    "faq": [
        ("Are these tools free?",
         "Yes. There is no account, no trial and no email gate. Use them as often as you like."),
        ("Is my invoice data sent anywhere?",
         "No. The maths and the wording are worked out by JavaScript in your browser tab. The pages "
         "make no network requests with what you type, set no cookies and run no analytics."),
        ("How do the tools pick friendly, firm or final?",
         "They use the same tone ladder as the free Late Pay Desk CLI: how late the invoice is, how many "
         "reminders you have already sent, and whether the client missed a date they promised."),
    ],
}

TOOLS = [
    {
        "slug": "late-fee-calculator",
        "short": "Late fee calculator",
        "card": "Work out the late fee your contract allows to date, from a flat fee, a monthly "
                "percentage or both, with an optional grace period.",
        "title": "Late Fee Calculator for Invoices (Free, No Sign-up)",
        "description": (
            "Free late fee calculator for overdue invoices. Enter the amount, due date and the late "
            "fee in your contract (flat or % per month) to get days overdue, the fee to date and a "
            "sentence to paste into your reminder."
        ),
        "h1": "Late fee calculator for invoices",
        "intro": [
            "Enter the invoice and the late fee your contract or invoice terms set. You get the "
            "days overdue, the fee to date and a ready-to-paste sentence for your next reminder.",
        ],
        "app_name": "Late Pay Desk late fee calculator",
        "app_desc": "Calculates days overdue and a contract late fee (flat and/or simple monthly "
                    "percentage, optional grace period) for an invoice, in the browser.",
        "explainer_title": "How the late fee is worked out",
        "explainer": [
            "<strong>Days overdue</strong> counts calendar days from the due date to today. An invoice "
            "due on the 1st is 1 day overdue on the 2nd.",
            "<strong>Grace period.</strong> If your terms give the client some days after the due date "
            "before any fee applies, enter them. No fee is charged until the grace period ends, and "
            "interest days are counted from the end of it.",
            "<strong>Flat fee</strong> is charged once, as soon as the grace period is over.",
            "<strong>Percentage per month</strong> is simple interest on the invoice amount, never "
            "compounded. Choose how your contract counts it: by the day (the monthly rate times 12, "
            "divided by 365, for each day) or only for each full 30 days late.",
            "<strong>Charge only what your contract or invoice terms allow; rules vary by place.</strong> "
            "Some places cap late fees or interest, or require the rate to be agreed in writing "
            "before the work starts. This calculator does not know your local rules, so it does not "
            "suggest a rate. Check your contract and local law before you add a fee.",
        ],
        "faq": [
            ("How do I calculate a late fee on an invoice?",
             "Find the late fee in your contract or on the invoice. For a flat fee, add it once the "
             "invoice is past due (and past any grace period). For a monthly percentage, multiply "
             "the invoice amount by the rate, then by the time late: by the day, that is the monthly "
             "rate times 12, divided by 365, for each day overdue."),
            ("Can I charge a late fee if it is not in my contract?",
             "Usually you should not add a fee the client never agreed to. It is safer to put late "
             "fee terms in your contract and on every invoice for future work. Rules vary by place, "
             "so check your local law."),
            ("What late fee percentage is allowed?",
             "It depends on where you and your client are and on what your contract says. This "
             "calculator deliberately publishes no legal limits. Use the rate in your agreement, "
             "and check local law if you are unsure."),
            ("Is the interest compounded?",
             "No. The calculator uses simple interest on the original invoice amount, which is the "
             "most common way freelance contracts word it. If your contract compounds, the result "
             "here will be lower than your contract allows."),
            ("Does this tool save or send my numbers?",
             "No. Everything is calculated in your browser. Nothing you type is sent to us or stored."),
        ],
        "related_templates": ["overdue-invoice-email-template", "payment-reminder-email-templates"],
    },
    {
        "slug": "payment-reminder-generator",
        "short": "Payment reminder email generator",
        "card": "Write a friendly, firm or final payment reminder with a subject line, picked from "
                "how late the invoice is. Copy and send from your own email.",
        "title": "Payment Reminder Email Generator (Free, Friendly to Final)",
        "description": (
            "Free payment reminder email generator for freelancers. Enter the client, invoice, "
            "amount and due date and get a subject line and email at the right tone: friendly, "
            "firm or final. No sign-up."
        ),
        "h1": "Payment reminder email generator",
        "intro": [
            "Fill in the invoice details and get a reminder email with a subject line, at the tone "
            "the invoice calls for. Change the tone if you know better, then copy it into your own "
            "email.",
        ],
        "app_name": "Late Pay Desk payment reminder email generator",
        "app_desc": "Drafts a payment reminder email (subject and body) at a friendly, firm or "
                    "final tone chosen from days overdue, in the browser.",
        "explainer_title": "How the tone is picked",
        "explainer": [
            "The generator uses the same ladder as the free Late Pay Desk CLI. It takes the higher "
            "of two rungs: one from how late the invoice is (friendly up to 21 days, firm from 22 "
            "to 45, final from 46) and one from how many reminders you have already sent (none: "
            "friendly, one: firm, two or more: final).",
            "If the client promised to pay by a date that has now passed, it goes up one rung and "
            "the email mentions the promise. It never picks final as your first reminder: with no "
            "earlier reminders it stops at firm. You can still choose any tone yourself.",
            "The firm email asks the client to confirm a payment date within 5 days. The final "
            "notice sets a pay-by date 7 days out and offers a payment plan.",
        ],
        "faq": [
            ("How do I write a payment reminder email?",
             "Keep it short and specific: the invoice number, the amount, the due date and how to "
             "pay. Start friendly, assume it slipped, and give a clear next step. Get firmer with each "
             "reminder rather than starting harsh."),
            ("What should the subject line of a payment reminder say?",
             "Put the invoice number, the amount and the due date or days overdue in the subject, so "
             "the client (or their accounts team) can find the invoice without opening anything."),
            ("How long should I wait between payment reminders?",
             "About a week. That gives the client time to act, and it is the gap the Late Pay Desk "
             "CLI uses before it suggests the next reminder."),
            ("When should I send a final notice?",
             "After at least one earlier reminder, usually when the invoice is more than about six "
             "weeks late or you have already sent two reminders. Only say you will take a next step "
             "you are actually prepared to take."),
            ("Is the 'Drafted with Late Pay Desk' line added automatically?",
             "No. It is off unless you tick the box. Your email is yours."),
            ("Does this generator store or send my client's details?",
             "No. The email is written in your browser. Nothing you type is sent to us or stored."),
        ],
        "related_templates": ["payment-reminder-email-templates", "how-to-ask-client-for-payment",
                              "missed-payment-promise-email"],
    },
    {
        "slug": "invoice-follow-up-schedule",
        "short": "Invoice follow-up schedule",
        "card": "Get the dates to send each reminder from your invoice date and payment terms, "
                "and download them as a calendar file.",
        "title": "Invoice Follow-up Schedule: When to Send Each Payment Reminder",
        "description": (
            "Free invoice follow-up schedule. Enter the invoice date and terms (net 7, 14, 30, 60 or "
            "custom) to get the date for each payment reminder, and download them as an .ics "
            "calendar file."
        ),
        "h1": "Invoice follow-up schedule",
        "intro": [
            "Enter the invoice date and the payment terms. You get the date to send each reminder, "
            "from a heads-up before the due date to the final notice, and a calendar file to import "
            "into Google Calendar, Apple Calendar or Outlook.",
        ],
        "app_name": "Late Pay Desk invoice follow-up schedule",
        "app_desc": "Builds a payment reminder schedule from an invoice date and payment terms "
                    "and exports it as an .ics calendar file, in the browser.",
        "explainer_title": "How the schedule works",
        "explainer": [
            "The due date is the invoice date plus the payment terms (net 30 means 30 days after "
            "the invoice date).",
            "If the terms are 7 days or longer, the first entry is an optional heads-up 3 days "
            "before the due date. Then, if the money has not arrived: a friendly reminder the day "
            "after the due date, a firm one a week later, and a final notice a week after that. "
            "The last entry is the pay-by date the final notice sets.",
            "These are the dates the free Late Pay Desk CLI would suggest if nothing changes. When "
            "the client pays, delete the rest. If they promise a date, hold off until the day after "
            "it, then pick the ladder up again.",
            "The calendar file is made in your browser. The events are all-day reminders for you, "
            "not invitations, and nobody else is added to them.",
        ],
        "faq": [
            ("When should I follow up on an unpaid invoice?",
             "The day after it is due, with a friendly reminder. If there is no reply, follow up about "
             "a week later in a firmer tone, and send a final notice a week after that."),
            ("What does net 30 mean?",
             "Payment is due 30 days after the invoice date. Net 7, net 14 and net 60 work the same "
             "way. If your invoice says something else, such as 30 days from receipt, use the custom "
             "option and count from the date that applies."),
            ("How do I add the reminders to my calendar?",
             "Download the .ics file and open it, or import it in Google Calendar (Settings, Import "
             "and export), Apple Calendar (File, Import) or Outlook (Add calendar, Upload from file)."),
            ("Should I send a reminder before the invoice is due?",
             "It is optional. A short heads-up a few days before helps with clients who pay late "
             "because the invoice got buried. Skip it for clients who always pay on time."),
            ("Is anything uploaded when I make the calendar file?",
             "No. The file is generated in your browser and saved straight to your device."),
        ],
        "related_templates": ["payment-reminder-email-templates", "partial-payment-follow-up-email"],
    },
]

# One contextual link per template page: (tool slug, sentence before the link, link text).
TEMPLATE_TOOL_LINKS = {
    "payment-reminder-email-templates": (
        "payment-reminder-generator",
        "Want it filled in for you?",
        "Generate a reminder with your client, amount and dates",
    ),
    "how-to-ask-client-for-payment": (
        "payment-reminder-generator",
        "Not sure which tone to use?",
        "The reminder generator picks it from how late the invoice is",
    ),
    "overdue-invoice-email-template": (
        "late-fee-calculator",
        "If your contract sets a late fee,",
        "work out the fee to date with the late fee calculator",
    ),
    "missed-payment-promise-email": (
        "payment-reminder-generator",
        "Enter the promised date in the",
        "payment reminder generator and it writes the missed-promise line for you",
    ),
    "partial-payment-follow-up-email": (
        "invoice-follow-up-schedule",
        "Planning when to chase the balance?",
        "Get the reminder dates as a calendar file",
    ),
}
