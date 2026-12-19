"""Copy for the SEO template pages. Pure data; landing/build.py renders it.

Wording follows the product's tone ladder in src/latepaydesk/core.py
(draft_reminder and suggest_tone): friendly, then firm, then final, never
final as the first email, about 7 days between touches, a missed promise goes
up one rung, part payments thank the client and ask only for the balance.

Rules for this file: no em dashes, no invented statistics, legal points stay
general and hedged. Placeholders in emails use [square brackets].
"""

SIGN = "[Your name]"

LEGAL_NOTE = (
    "These templates are general writing help, not legal advice. Rules on late fees, "
    "interest, stopping work and debt collection differ by country and state. "
    "Check your local law and your contract before you mention any of them."
)

# Shown on every page and on the index: the same rules the tool uses.
LADDER_ROWS = [
    ("Friendly", "Up to about 3 weeks late, and no reminder sent yet",
     "Assume it slipped. Give the facts and an easy way to pay."),
    ("Firm", "About 3 to 6 weeks late, or after one reminder",
     "Say how late it is and ask for a payment date by a set day."),
    ("Final", "Over 6 weeks late, or after two reminders",
     "Set a pay-by date and say what you will do next. Never your first email."),
]

PAGES = [
    # ------------------------------------------------------------------ 1
    {
        "slug": "payment-reminder-email-templates",
        "short": "Payment reminder email templates",
        "title": "Payment Reminder Email Templates: Friendly, Firm and Final",
        "h1": "Payment reminder email templates: friendly, firm and final",
        "description": (
            "Copy-paste payment reminder emails for freelancers, in three tones: friendly, "
            "firm and final. Includes when to send each one and how long to wait between them."
        ),
        "intro": [
            "A payment reminder works best when its tone matches the situation. A first nudge "
            "that sounds like a threat damages a good client relationship. A third email that "
            "still says \"no rush\" teaches a slow payer that nothing will happen.",
            "The templates below follow a simple ladder: <strong>friendly</strong>, then "
            "<strong>firm</strong>, then <strong>final</strong>. Move up a rung when the invoice "
            "gets older or when a reminder goes unanswered, and leave about a week between "
            "emails.",
        ],
        "show_ladder": True,
        "templates": [
            {
                "tone": "Friendly",
                "name": "Heads-up before the due date",
                "when": (
                    "A few days before a large invoice is due, or with a client who has paid "
                    "late before. It is not a reminder of a problem, so keep it light."
                ),
                "subject": "Heads up: invoice [INV-0042] ([amount]) is due [due date]",
                "body": (
                    "Hi [Client name],\n\n"
                    "I hope all is well. Just a quick note that invoice [INV-0042] for [amount] "
                    "is due on [due date].\n\n"
                    "You can pay by [bank transfer / card link / other method]. If you need "
                    "another copy of the invoice or anything is unclear, just reply here.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Friendly",
                "name": "First reminder, just overdue",
                "when": (
                    "Up to about three weeks past the due date, when you have not sent a "
                    "reminder yet. Assume it was missed, not refused."
                ),
                "subject": "Quick reminder: invoice [INV-0042] ([amount]) was due [due date]",
                "body": (
                    "Hi [Client name],\n\n"
                    "I hope all is well. Just a quick note that invoice [INV-0042] for [amount] "
                    "was due on [due date].\n\n"
                    "If payment is already on its way, thank you, and please ignore this. "
                    "If you need another copy of the invoice or anything is unclear, just "
                    "reply here.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "Second reminder, asking for a date",
                "when": (
                    "About three to six weeks late, or a week after a friendly reminder got no "
                    "reply. Ask a direct question with a reply-by day, about five days out."
                ),
                "subject": "Invoice [INV-0042] ([amount]) is [N] days overdue",
                "body": (
                    "Hi [Client name],\n\n"
                    "I'm following up on invoice [INV-0042] for [amount], which was due on "
                    "[due date] and is now [N] days overdue. I last wrote about it on "
                    "[date of last reminder].\n\n"
                    "Could you confirm by [reply-by date] when payment will be made? If there "
                    "is a problem with the invoice, let me know and we can sort it out.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
            {
                "tone": "Final",
                "name": "Final notice",
                "when": (
                    "More than about six weeks late, or after two reminders. Only promise a next "
                    "step you are willing and allowed to take."
                ),
                "subject": "Final notice: invoice [INV-0042] ([amount]), [N] days overdue",
                "body": (
                    "Hi [Client name],\n\n"
                    "This is my final reminder about invoice [INV-0042] for [amount], due on "
                    "[due date] and now [N] days overdue. I have followed up [2] times so far. "
                    "I last wrote about it on [date of last reminder].\n\n"
                    "Please arrange payment by [pay-by date, about 7 days out]. If I don't hear "
                    "from you by then, I will pause any further work and look at other ways to "
                    "recover the balance.\n\n"
                    "If something is holding this up, reply and we can agree a payment plan.\n\n"
                    f"Regards,\n{SIGN}"
                ),
            },
        ],
        "after": [
            "<strong>Before you hit send:</strong> attach the invoice again, check the amount and "
            "invoice number, and send it to whoever actually pays (often an accounts address, not "
            "your project contact). After you send it, write down the date and the tone. That "
            "record is what tells you which email comes next.",
        ],
        "faq": [
            (
                "How many payment reminders should I send before a final notice?",
                "A common pattern is two: a friendly reminder, then a firm one, then the final "
                "notice. Whatever you choose, avoid making the final notice your first email. "
                "Your contract may also set its own steps.",
            ),
            (
                "How long should I wait between payment reminders?",
                "About a week is a reasonable gap. It gives the client time to reply or pay, and "
                "it is short enough that the invoice does not drift for months.",
            ),
            (
                "Should I mention late fees in a payment reminder?",
                "Only if your contract or invoice terms allow them. Rules on late fees and "
                "interest differ by country and state, so check your local law and your contract "
                "first. This page is not legal advice.",
            ),
            (
                "What if the client says the work is wrong or disputes the invoice?",
                "Stop sending reminders and deal with the dispute first. Reminders on an invoice "
                "the client is questioning usually make things worse.",
            ),
        ],
    },
    # ------------------------------------------------------------------ 2
    {
        "slug": "how-to-ask-client-for-payment",
        "short": "How to ask a client for payment politely",
        "title": "How to Ask a Client for Payment Politely (Email and Text Scripts)",
        "h1": "How to ask a client for payment politely",
        "description": (
            "Polite ways to ask a client for payment, from sending the invoice to asking for a "
            "payment date. Copy-paste emails and a short text message script for freelancers."
        ),
        "intro": [
            "Asking for money you have earned is not rude. Most of the awkwardness comes from "
            "vague emails that make the client do work: find the invoice, work out the amount, "
            "guess how to pay. A polite ask is a clear one.",
        ],
        "tips_title": "Six habits that keep it polite and effective",
        "tips": [
            "<strong>Make paying easy.</strong> Every message has the invoice number, the amount, "
            "the due date and how to pay. Attach the invoice again.",
            "<strong>Assume good faith first.</strong> The first follow-up treats the delay as an "
            "oversight.",
            "<strong>Ask a question with a date.</strong> \"Could you confirm by Friday when "
            "payment will be made?\" gets an answer. \"Just checking in\" often does not.",
            "<strong>One ask per email.</strong> Keep project updates in a separate thread.",
            "<strong>Find the person who pays.</strong> Your project contact may not run "
            "payments. Ask who does.",
            "<strong>Keep a record.</strong> Note each email, call and promised date. It tells "
            "you what to send next and helps if things go wrong.",
        ],
        "templates": [
            {
                "tone": "Friendly",
                "name": "Sending the invoice (set expectations early)",
                "when": (
                    "When you send the invoice. Stating the due date and payment method up front "
                    "makes every later reminder simpler."
                ),
                "subject": "Invoice [INV-0042] for [project]: [amount], due [due date]",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thanks again for the work on [project]. Attached is invoice [INV-0042] for "
                    "[amount], due on [due date].\n\n"
                    "You can pay by [bank transfer / card link / other method]. If invoices "
                    "should go to someone else on your side, let me know who and I'll send it "
                    "there too.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Friendly",
                "name": "On the due date",
                "when": (
                    "The day the invoice is due, for clients who have not paid you before or "
                    "who tend to need a nudge."
                ),
                "subject": "Invoice [INV-0042] ([amount]) is due today",
                "body": (
                    "Hi [Client name],\n\n"
                    "I hope all is well. Just a quick note that invoice [INV-0042] for [amount] "
                    "is due today.\n\n"
                    "If payment is already on its way, thank you, and please ignore this. If "
                    "you need another copy of the invoice or anything is unclear, just reply "
                    "here.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Friendly",
                "name": "Who handles payments?",
                "when": (
                    "When a reminder went unanswered and you suspect the invoice is sitting with "
                    "the wrong person."
                ),
                "subject": "Who should I send invoice [INV-0042] to?",
                "body": (
                    "Hi [Client name],\n\n"
                    "Quick question: who on your side handles supplier payments? I'd like to make "
                    "sure invoice [INV-0042] for [amount], due on [due date], reached the right "
                    "person.\n\n"
                    "If you can share their email, I'll send it straight to them so you don't "
                    "have to forward anything.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "Politely asking for a payment date",
                "when": (
                    "After a friendly reminder got no reply and about a week has passed. Still "
                    "polite, but it asks for a specific answer by a specific day."
                ),
                "subject": "Invoice [INV-0042] ([amount]) is [N] days overdue",
                "body": (
                    "Hi [Client name],\n\n"
                    "I'm following up on invoice [INV-0042] for [amount], which was due on "
                    "[due date] and is now [N] days overdue.\n\n"
                    "Could you confirm by [reply-by date] when payment will be made? If there "
                    "is a problem with the invoice, let me know and we can sort it out.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
            {
                "tone": "Friendly",
                "name": "Short text or chat message",
                "when": (
                    "For clients you usually talk to by text, Slack or WhatsApp. Keep it short and "
                    "point to the email with the details."
                ),
                "subject": "",
                "body": (
                    "Hi [Client name], quick one: invoice [INV-0042] for [amount] was due on "
                    "[due date]. I've resent it by email. Could you let me know when it'll be "
                    f"paid? Thanks! [Your name]"
                ),
            },
        ],
        "faq": [
            (
                "Is it rude to ask a client for payment?",
                "No. You did the work on agreed terms. A clear, friendly message with the invoice "
                "number, amount, due date and how to pay is normal business communication.",
            ),
            (
                "When should I first ask about a late payment?",
                "Many freelancers send a friendly note on the due date or a few days after it. "
                "Waiting weeks before the first message tends to make the conversation harder, "
                "not easier.",
            ),
            (
                "What if the client ignores my emails?",
                "Check that you are writing to the person who pays, then try a different channel "
                "such as a phone call. Move up to a firm and then a final tone, about a week "
                "apart, and keep a record of every attempt.",
            ),
            (
                "Can I stop work until I am paid?",
                "It depends on your contract and local law. Many contracts allow pausing work "
                "over unpaid invoices, but check yours before you say it. This is not legal "
                "advice.",
            ),
        ],
    },
    # ------------------------------------------------------------------ 3
    {
        "slug": "overdue-invoice-email-template",
        "short": "Overdue invoice email templates",
        "title": "Overdue Invoice Email Templates for 7, 30 and 45+ Days Late",
        "h1": "Overdue invoice email templates",
        "description": (
            "Overdue invoice emails for a week late, a month late and 45+ days late, plus a "
            "payment plan offer and a resend to accounts payable. Copy, fill in, send."
        ),
        "intro": [
            "How late an invoice is should change what you write. A week late, it was probably "
            "missed. A month late, you need a date. Past six weeks, you need a deadline and a "
            "clear next step. Pick the template that matches how late it is and how many times "
            "you have already asked.",
        ],
        "show_ladder": True,
        "templates": [
            {
                "tone": "Friendly",
                "name": "About a week overdue",
                "when": "The first message after the due date. No reminder sent yet.",
                "subject": "Quick reminder: invoice [INV-0042] ([amount]) was due [due date]",
                "body": (
                    "Hi [Client name],\n\n"
                    "I hope all is well. Just a quick note that invoice [INV-0042] for [amount] "
                    "was due on [due date]. I've attached it again for convenience.\n\n"
                    "If payment is already on its way, thank you, and please ignore this. If "
                    "you need anything else from me to process it, just reply here.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "About 30 days overdue",
                "when": (
                    "A month late, or a week after a friendly reminder with no reply. It states "
                    "the facts and asks for a payment date."
                ),
                "subject": "Invoice [INV-0042] ([amount]) is [N] days overdue",
                "body": (
                    "Hi [Client name],\n\n"
                    "I'm following up on invoice [INV-0042] for [amount], which was due on "
                    "[due date] and is now [N] days overdue. I last wrote about it on "
                    "[date of last reminder].\n\n"
                    "Could you confirm by [reply-by date] when payment will be made? If there "
                    "is a problem with the invoice, let me know and we can sort it out.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
            {
                "tone": "Final",
                "name": "45 or more days overdue: final notice",
                "when": (
                    "After at least one earlier reminder, usually two. Only name a next step you "
                    "are prepared to take and that your contract and local law allow."
                ),
                "subject": "Final notice: invoice [INV-0042] ([amount]), [N] days overdue",
                "body": (
                    "Hi [Client name],\n\n"
                    "This is my final reminder about invoice [INV-0042] for [amount], due on "
                    "[due date] and now [N] days overdue. I have followed up [2] times so far. "
                    "I last wrote about it on [date of last reminder].\n\n"
                    "Please arrange payment by [pay-by date, about 7 days out]. If I don't hear "
                    "from you by then, I will pause any further work and look at other ways to "
                    "recover the balance.\n\n"
                    "If something is holding this up, reply and we can agree a payment plan.\n\n"
                    f"Regards,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "Offering a payment plan",
                "when": (
                    "When the client says cash is tight. Splitting the balance into dated "
                    "installments often beats waiting for the full amount."
                ),
                "subject": "Payment plan for invoice [INV-0042]",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thanks for letting me know. To make invoice [INV-0042] ([amount]) easier, "
                    "I can split it into [3] payments:\n\n"
                    "- [amount 1] by [date 1]\n"
                    "- [amount 2] by [date 2]\n"
                    "- [amount 3] by [date 3]\n\n"
                    "Could you reply to confirm this works? If a payment is going to be late, "
                    "please tell me before the date rather than after.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
            {
                "tone": "Friendly",
                "name": "Resending to accounts payable",
                "when": (
                    "When your contact says they passed it on, or you have been given an accounts "
                    "or finance address. Copy your contact so nothing gets lost."
                ),
                "subject": "Invoice [INV-0042] from [your business] ([amount], due [due date])",
                "body": (
                    "Hello,\n\n"
                    "[Contact name] asked me to send invoice [INV-0042] to you. It covers "
                    "[project], for [amount], and was due on [due date]. The invoice is "
                    "attached.\n\n"
                    "Payment details: [bank details / payment link]. If you need a supplier form "
                    "or tax details from me before you can pay, let me know what to send.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
        ],
        "faq": [
            (
                "When is an invoice considered overdue?",
                "Usually the day after the due date shown on the invoice. If the invoice has no "
                "due date, many freelancers treat it as due 30 days after it was issued, but your "
                "contract or local law may say otherwise.",
            ),
            (
                "Can I charge interest on an overdue invoice?",
                "Sometimes. Some places give businesses a right to interest or compensation on "
                "late commercial payments, and elsewhere it depends on what your contract says. "
                "Check your local law and your contract before adding any charge. This is not "
                "legal advice.",
            ),
            (
                "What can I do after a final notice is ignored?",
                "Common options include pausing work, a formal letter, a small claims process or "
                "a collection agency. Which ones are open to you depends on where you and the "
                "client are and on your contract, so get local advice before acting.",
            ),
            (
                "Should I copy someone else on an overdue invoice email?",
                "If you have an accounts or finance address, include it. Copying your contact's "
                "manager is a bigger step; save it for when direct reminders have failed.",
            ),
        ],
    },
    # ------------------------------------------------------------------ 4
    {
        "slug": "missed-payment-promise-email",
        "short": "When a client misses a promised payment date",
        "title": "What to Say When a Client Misses a Promised Payment Date",
        "h1": "What to say when a client misses a promised payment date",
        "description": (
            "Email templates for when a client promised to pay by a date and did not. Confirm "
            "promises in writing, follow up the next day, and step up the tone."
        ),
        "intro": [
            "A missed promise is different from a plain late payment. The client has already "
            "agreed a date, so you do not need to ask for one. You hold them to their own "
            "words.",
            "Two habits help. First, confirm every promise in writing the day you get it. "
            "Second, follow up the day after the promised date, not a week later, and move one "
            "rung up the ladder: a missed promise after a friendly email gets a firm one.",
        ],
        "templates": [
            {
                "tone": "Friendly",
                "name": "Confirming a promise in writing",
                "when": (
                    "The same day a client tells you, by phone or message, when they will pay. "
                    "It gives you a written date to refer back to."
                ),
                "subject": "Re: invoice [INV-0042]: payment by [promised date]",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thanks for getting back to me. Just confirming what we agreed: invoice "
                    "[INV-0042] for [amount] will be paid by [promised date].\n\n"
                    "If anything changes, please let me know before then.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "The day after a missed promise",
                "when": (
                    "The first business day after the promised date, if nothing arrived. Mention "
                    "the promise plainly and ask for a firm answer."
                ),
                "subject": "Invoice [INV-0042] ([amount]): payment expected [promised date]",
                "body": (
                    "Hi [Client name],\n\n"
                    "I'm following up on invoice [INV-0042] for [amount], which was due on "
                    "[due date] and is now [N] days overdue.\n\n"
                    "When we last spoke you expected payment by [promised date], but I haven't "
                    "received it yet.\n\n"
                    "Could you confirm by [reply-by date] when payment will be made? If there "
                    "is a problem, let me know and we can sort it out.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
            {
                "tone": "Final",
                "name": "Missed promise after earlier reminders",
                "when": (
                    "When you had already sent at least one reminder before the promise, and the "
                    "promised date has now passed too."
                ),
                "subject": "Final notice: invoice [INV-0042] ([amount]), [N] days overdue",
                "body": (
                    "Hi [Client name],\n\n"
                    "This is my final reminder about invoice [INV-0042] for [amount], due on "
                    "[due date] and now [N] days overdue. I have followed up [2] times so far.\n\n"
                    "When we last spoke you expected payment by [promised date], but I haven't "
                    "received it yet.\n\n"
                    "Please arrange payment by [pay-by date, about 7 days out]. If I don't hear "
                    "from you by then, I will pause any further work and look at other ways to "
                    "recover the balance.\n\n"
                    "If something is holding this up, reply and we can agree a payment plan.\n\n"
                    f"Regards,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "A second missed date: ask for part now",
                "when": (
                    "When a client keeps moving the date. Asking for part of the balance now "
                    "tests whether the new date is real."
                ),
                "subject": "Invoice [INV-0042]: second missed payment date",
                "body": (
                    "Hi [Client name],\n\n"
                    "Invoice [INV-0042] for [amount] was due on [due date]. You expected to pay "
                    "by [first promised date] and then by [second promised date], and it hasn't "
                    "arrived.\n\n"
                    "I'd like to resolve this without more back and forth. Could you pay "
                    "[part amount] by [date] and the remaining [balance] by [date]? Please reply "
                    "to confirm.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "Accepting a new date, on the record",
                "when": (
                    "When the client apologizes and offers a new date you are willing to accept. "
                    "Keep it short, and make the date and amount unambiguous."
                ),
                "subject": "Re: invoice [INV-0042]: new payment date [new date]",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thanks for the update. I'll note [new date] as the date for the full "
                    "[amount] on invoice [INV-0042].\n\n"
                    "If it doesn't arrive by then, I'll need to treat the invoice as seriously "
                    "overdue and follow up formally.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
        ],
        "faq": [
            (
                "How soon should I follow up after a client misses a promised payment date?",
                "The first business day after the date. Waiting another week signals that the "
                "promise did not really matter.",
            ),
            (
                "Should I accept a new payment date?",
                "Often yes, if it is specific and soon. Confirm it in writing, and consider "
                "asking for part of the balance now if the client has missed a date before.",
            ),
            (
                "Should I call instead of emailing?",
                "A call can work well after a missed promise, because it is harder to ignore. "
                "Follow it with a short email that confirms whatever was agreed.",
            ),
            (
                "Is a promise to pay legally binding?",
                "It depends on the circumstances and on local law. A written record of the "
                "promise is useful either way, but do not rely on it as legal protection without "
                "advice.",
            ),
        ],
    },
    # ------------------------------------------------------------------ 5
    {
        "slug": "partial-payment-follow-up-email",
        "short": "Partial payment received: follow-up emails",
        "title": "Partial Payment Received: Follow-Up Email Templates",
        "h1": "Partial payment received: follow-up email templates",
        "description": (
            "What to send when a client pays only part of an invoice: thank them, state the "
            "remaining balance, and follow up on it. Includes short payments and payment plans."
        ),
        "intro": [
            "A part payment is good news that makes the next email awkward. The fix is simple: "
            "thank the client for what arrived, state the exact remaining balance, and from then "
            "on chase only that balance.",
            "Keep the original invoice number in every message so the payment and the balance "
            "match up in their records and in yours.",
        ],
        "templates": [
            {
                "tone": "Friendly",
                "name": "Thanks, and here is the balance",
                "when": (
                    "Right after a part payment arrives, when the rest is due now or overdue."
                ),
                "subject": "Thank you: remaining balance on invoice [INV-0042]",
                "body": (
                    "Hi [Client name],\n\n"
                    "I hope all is well. Thank you for the [amount paid] received on "
                    "[payment date]. Just a quick note that the remaining balance of [balance] "
                    "on invoice [INV-0042] ([invoice total] total) was due on [due date].\n\n"
                    "If the rest is already on its way, thank you, and please ignore this. If "
                    "anything is unclear, just reply here.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Firm",
                "name": "Remaining balance still overdue",
                "when": (
                    "About a week after the friendly note, if the balance has not arrived."
                ),
                "subject": "Remaining balance on invoice [INV-0042]: [balance] overdue",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thank you for the [amount paid] received on [payment date]. I'm following "
                    "up on the remaining balance of [balance] on invoice [INV-0042] "
                    "([invoice total] total), which was due on [due date] and is now [N] days "
                    "overdue.\n\n"
                    "Could you confirm by [reply-by date] when the balance will be paid? If "
                    "there is a problem with the invoice, let me know and we can sort it out.\n\n"
                    f"Thank you,\n{SIGN}"
                ),
            },
            {
                "tone": "Final",
                "name": "Final notice on the balance",
                "when": (
                    "After two reminders about the balance, or when it is well past due. Same "
                    "rules as any final notice: only state next steps you will actually take."
                ),
                "subject": "Final notice: [balance] remaining on invoice [INV-0042]",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thank you for the [amount paid] received on [payment date]. This is my final "
                    "reminder about the remaining balance of [balance] on invoice [INV-0042] "
                    "([invoice total] total), due on [due date] and now [N] days overdue. I have "
                    "followed up [2] times so far.\n\n"
                    "Please arrange payment by [pay-by date, about 7 days out]. If I don't hear "
                    "from you by then, I will pause any further work and look at other ways to "
                    "recover the balance.\n\n"
                    "If something is holding this up, reply and we can agree a payment plan.\n\n"
                    f"Regards,\n{SIGN}"
                ),
            },
            {
                "tone": "Friendly",
                "name": "Short payment (fees or a typo)",
                "when": (
                    "When the amount received is slightly less than invoiced, often because of "
                    "bank or transfer fees or a mistyped figure. Assume it was accidental."
                ),
                "subject": "Invoice [INV-0042]: small difference in payment",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thank you for paying invoice [INV-0042]. I received [amount received], and "
                    "the invoice was for [invoice total], so [difference] is still outstanding. "
                    "It may be a transfer fee taken along the way.\n\n"
                    "Could you send the difference when you next make a payment run? If you "
                    "see a different amount on your side, let me know and I'll check mine.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
            {
                "tone": "Friendly",
                "name": "Confirming an installment schedule",
                "when": (
                    "When the part payment is the first of several you agreed. Write down the "
                    "remaining dates so there is no confusion later."
                ),
                "subject": "Invoice [INV-0042]: payment schedule",
                "body": (
                    "Hi [Client name],\n\n"
                    "Thank you for the first payment of [amount paid], received on "
                    "[payment date]. As agreed, the remaining [balance] on invoice [INV-0042] "
                    "will come in [2] parts:\n\n"
                    "- [amount] by [date]\n"
                    "- [amount] by [date]\n\n"
                    "I'll send a short reminder a few days before each date.\n\n"
                    f"Thanks,\n{SIGN}"
                ),
            },
        ],
        "faq": [
            (
                "Should I thank a client for a partial payment?",
                "Yes. It acknowledges good faith, confirms the amount you received, and makes "
                "the request for the balance easier to read.",
            ),
            (
                "If I accept a partial payment, do I give up the rest?",
                "Usually you can accept a part payment and still ask for the balance. Take care "
                "if the client says the payment is in full settlement of a disputed amount: in "
                "some places that can matter legally. Reply in writing that the balance is still "
                "owed and check your local law. This is not legal advice.",
            ),
            (
                "Should the reminder show the full invoice amount or only the balance?",
                "Lead with the remaining balance and mention the invoice total in brackets. That "
                "way nobody pays the full amount twice or argues about which figure is right.",
            ),
            (
                "How do I keep track of balances across several invoices?",
                "A spreadsheet with payments listed against each invoice number works. Whatever "
                "you use, update it the day money arrives, before you send the next reminder.",
            ),
        ],
    },
]
