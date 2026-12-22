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
    "title": "Free Invoice Tools for Freelancers: Late Fee, Reminders, Final Notice, Demand Letter",
    "description": (
        "Free, no-signup tools for getting paid: a client invoice card, a late fee calculator, a payment reminder email "
        "generator, an invoice follow-up schedule, a final payment notice letter, a demand letter "
        "for unpaid invoices and invoice payment terms wording. Runs in your browser."
    ),
    "h1": "Free tools for chasing unpaid invoices",
    "intro": [
        "Seven small tools for getting paid: ask the client how they handle invoices and set clear "
        "payment terms before the work starts, then "
        "chase politely when an invoice goes quiet, up to a formal demand letter if it comes to "
        "that. No sign-up, nothing to install, and nothing "
        "you type is sent to us.",
    ],
    "faq": [
        ("Are these tools free?",
         "Yes. There is no account, no trial and no email gate. Use them as often as you like."),
        ("Is my invoice data sent anywhere?",
         "No. The maths and the wording are worked out by JavaScript in your browser tab. The pages "
         "never send what you type to us, set no cookies and run no third-party analytics. The Before I start card "
         "puts its details in a link that you send yourself. The site only counts arrivals, by the kind of link they "
         "came from, and how often cards are created, opened, answered and turned into a checklist, all anonymously."),
        ("How do the tools pick friendly, firm or final?",
         "They use the same tone ladder as the free Late Pay Desk CLI: how late the invoice is, how many "
         "reminders you have already sent, and whether the client missed a date they promised."),
    ],
}

TOOLS = [
    {
        "slug": "before-i-start",
        "short": "Before I start client card",
        "card": "Send a new client one friendly link with five invoice questions. They tap the answers, "
                "and you get a checklist for their invoice: PO number, inbox, due date and who approves.",
        "title": "Before I Start: Free Invoice Questions to Ask a New Client",
        "description": (
            "Free client card for freelancers. Send one link that asks about the PO number, invoice "
            "inbox, payment day, payment clock and approver, and get an invoice checklist back. No sign-up."
        ),
        "h1": "Before I start: five invoice questions for a new client",
        "intro": [
            "Send your client one friendly link at the start of a job. Whoever handles invoices taps five "
            "answers and sends them back, and you get a checklist for that client's invoice.",
        ],
        "privacy_line": (
            "The card and the answers live inside the links, not on our server, so nothing entered here "
            "reaches us. Anyone who has a link can read what is in it."
        ),
        "app_name": "Late Pay Desk Before I start client card",
        "app_desc": "Makes a link with five invoice questions for a new client and turns the client's "
                    "answers into an invoice checklist, in the browser.",
        "explainer_title": "Why ask these five questions first",
        "explainer": [
            "<strong>PO number.</strong> Some companies issue a purchase order (PO) for each job and match "
            "invoices to it. An invoice without the number may be sent back or sit in a queue.",
            "<strong>The right inbox.</strong> The person who hired you is often not the person who pays you. "
            "Many companies use one address for all invoices.",
            "<strong>The payment day.</strong> Many accounts teams pay in batches on a set day, called a payment "
            "run. An invoice that arrives after the cutoff usually waits for the next one.",
            "<strong>When the clock starts.</strong> 30 days from the invoice date and 30 days from approval are "
            "different dates. Agree on it in writing with your "
            "<a href=\"/tools/payment-terms-generator/\">payment terms</a>.",
            "<strong>Who approves.</strong> If an invoice goes quiet, it may simply be waiting for someone's yes. "
            "The card asks for a role, not a person's name.",
            "These are common accounts payable practices, and they vary by company. Your contract comes first. "
            "This is not legal advice.",
        ],
        "faq": [
            ("What should I ask a new client about invoicing?",
             "Ask whether invoices need a PO number, which inbox takes them, what day payments usually run, "
             "when the payment clock starts and who approves invoices. Asking before the work starts is "
             "easier than asking after an invoice is late."),
            ("How does the card work?",
             "You make a link and send it to your client yourself. They tap their answers and send them back "
             "to you as text or as a reply link. Open the link, or paste the text on this page, and you get "
             "the checklist. We never email your client."),
            ("Where are the questions and answers stored?",
             "Only in the links. The details sit after the # sign in the web address, and browsers do not send "
             "that part to a website. Nothing entered on the card reaches our server. Anyone who has a link can "
             "read what is in it, so send it only to the people who need it."),
            ("Do you count how the card is used?",
             "Yes, anonymously. We count how many cards are created, opened, answered and turned into a "
             "checklist, as daily totals. The counts hold no names, answers, emails or visitor ids."),
            ("What if the client does not know an answer?",
             "Every question has Not sure yet. The checklist lists what is still unknown and worded questions "
             "you can ask."),
            ("How is the due date worked out?",
             "It adds your payment terms to the day the client says the clock starts: the invoice date, the day "
             "the invoice is received or the day it is approved. If your contract says something else, use "
             "your contract."),
        ],
        "related_templates": ["how-to-ask-client-for-payment", "payment-reminder-email-templates"],
    },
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
        "after_form": "New client? <a href=\"/tools/before-i-start/\">Ask how they handle invoices before you start</a>, so the first date is right.",
        "related_templates": ["payment-reminder-email-templates", "partial-payment-follow-up-email"],
    },
    {
        "slug": "final-notice-letter",
        "short": "Final payment notice letter",
        "card": "Write a firm, professional final notice before collections, with a pay-by date "
                "and only the next steps you choose. Copy it or download it as a text file.",
        "title": "Final Notice Before Collections: Free Final Payment Notice Letter Generator",
        "description": (
            "Free final payment notice generator. Enter the client, invoice, amount, due date and "
            "reminders sent, set a pay-by date and pick your next steps. Get a firm, professional "
            "letter to copy or download. No sign-up."
        ),
        "h1": "Final payment notice letter generator",
        "intro": [
            "When friendly and firm reminders have not worked, a final notice sets one last date "
            "to pay and says plainly what happens next. Fill in the details, tick only the steps "
            "you will actually take, and get a letter you can email, print or post.",
        ],
        "app_name": "Late Pay Desk final payment notice generator",
        "app_desc": "Drafts a final payment notice letter for an overdue invoice, with a pay-by "
                    "date and only the next steps the user selects, in the browser.",
        "explainer_title": "What a good final notice does",
        "explainer": [
            "<strong>It states the facts.</strong> The invoice number, the amount, the original due "
            "date, how many days overdue it is and how many times you have already followed up. "
            "No adjectives, no blame.",
            "<strong>It sets one clear date.</strong> The letter asks for payment by a specific day, "
            "7 days after the letter by default, so the client has time to arrange it.",
            "<strong>It says what happens next, and only what you will do.</strong> You choose the "
            "consequences: pausing further work, adding the late fee in your agreement, or referring "
            "the balance to a small claims court or a collection service. The letter never adds a "
            "step you did not pick. If you pick none, it sets the date and invites the client to "
            "raise any problem with the invoice.",
            "<strong>It leaves a door open.</strong> Offering a payment plan can get a reply from "
            "a client who cannot pay in full right now. You can switch it off.",
            "<strong>This is not legal advice.</strong> Only state consequences you are prepared and "
            "allowed to follow through on. Rules on late fees, stopping work, small claims and debt "
            "collection differ by country and state.",
            "The wording matches the final tone of the free Late Pay Desk CLI and the "
            "<a href=\"/templates/payment-reminder-email-templates\">final reminder template</a>, so "
            "it reads as the natural last step after a friendly and a firm reminder.",
            "<strong>Next step if the pay-by date passes:</strong> the "
            "<a href=\"/tools/demand-letter-generator/\">demand letter generator</a> writes a "
            "formal demand for payment with the late fee, a payment deadline and the one step "
            "you will take next.",
        ],
        "faq": [
            ("What is a final notice before collections?",
             "It is the last message you send about an unpaid invoice before taking a further step, "
             "such as handing the debt to a collection service or filing a small claim. It restates "
             "what is owed, sets a final date to pay and says what you will do if the date passes."),
            ("What should a final payment notice include?",
             "Your business and the client's name, the invoice number or numbers, the amount, the "
             "original due date, the reminders you have already sent, a pay-by date and the next "
             "step you will take. Keep it short and factual, and say how to pay."),
            ("How long should I give the client to pay after a final notice?",
             "Seven days is a common choice and is the default here. Give at least a few working "
             "days, and allow for time to post the letter if you are not sending it by email."),
            ("Can I threaten collections or court in a final notice?",
             "Only mention a step you genuinely intend to take and are allowed to take where you "
             "and the client are. Stating a consequence you never follow through on weakens every "
             "future notice, and some places restrict what a creditor may say. This is not legal "
             "advice; check your local rules."),
            ("Should a final notice be my first reminder?",
             "Usually not. Send a friendly reminder and then a firm one first. Jumping straight to "
             "a final notice can sour a working relationship over what may be a simple oversight."),
            ("Is my client's information sent anywhere?",
             "No. The letter is written in your browser, and the text file is saved straight to "
             "your device. Nothing you type is sent to us or stored."),
        ],
        "related_templates": ["payment-reminder-email-templates", "overdue-invoice-email-template",
                              "missed-payment-promise-email"],
    },
    {
        "slug": "demand-letter-generator",
        "ref": "tool-demand-letter",
        "share_ref": "share-demand-letter",
        "short": "Demand letter for unpaid invoices",
        "card": "The formal step after a final notice: a demand for payment with the amount, any "
                "contract late fee, a payment deadline and the one next step you choose.",
        "title": "Demand Letter for Unpaid Invoice: Free Generator for Freelancers",
        "description": (
            "Free demand letter generator for unpaid freelance invoices. Enter the client, "
            "invoice, amount and due date, add your contract late fee, set a deadline and choose "
            "your next step. Copy, download or open it in your email. No sign-up."
        ),
        "h1": "Demand letter generator for unpaid invoices",
        "intro": [
            "When a final notice has passed with no payment, a demand letter puts your claim in "
            "writing one last time: what is owed, by when, and what you will do next. Fill in "
            "the invoice, choose your next step, and get a firm, polite letter to send from your "
            "own email or by post.",
        ],
        "app_name": "Late Pay Desk demand letter generator",
        "app_desc": "Drafts a formal demand for payment letter for an unpaid freelance invoice, "
                    "with days overdue, an optional contract late fee, a payment deadline and one "
                    "next step chosen by the user, in the browser.",
        "explainer_title": "How a demand letter differs from a final notice",
        "explainer": [
            "<strong>A final notice is still a reminder.</strong> It sets one last pay-by date and "
            "keeps the tone of your earlier emails. If you have not sent one yet, start with the "
            "<a href=\"/tools/final-notice-letter/\">final payment notice letter</a>.",
            "<strong>A demand letter is the formal record.</strong> It is written to be read by "
            "someone other than your client too, such as a court clerk or a collection agency. "
            "So it states every fact in one place: the invoice, the original due date, the days "
            "overdue, the date of your final notice, any late fee and the total now due.",
            "<strong>The late fee comes from your contract.</strong> If your agreement sets a flat "
            "fee or a monthly percentage, enter it and the letter adds the fee to date, worked out "
            "the same way as the <a href=\"/tools/late-fee-calculator/\">late fee calculator</a> "
            "(simple interest, never compounded). Leave it blank if your contract has no late fee.",
            "<strong>One deadline, one next step.</strong> The deadline defaults to 10 days after "
            "the letter. You pick the single step you will take if it passes: a small claims "
            "filing, a collection agency, or pausing work. Only choose a step you are ready and "
            "allowed to take.",
            "<strong>It stays polite.</strong> The letter invites the client to dispute the amount "
            "or propose a payment date in writing. Firm and calm reads better to everyone who may "
            "see it later.",
            "<strong>Not legal advice.</strong> Small claims limits and late fee rules vary by "
            "state and country, so this tool does not state any. Check your local rules before "
            "you send the letter.",
        ],
        "faq": [
            ("What is a demand letter for an unpaid invoice?",
             "It is a formal written request for payment of a debt, sent after your reminders and "
             "final notice have not worked. It sets out what is owed and why, gives a deadline, "
             "and says what you will do if the deadline passes."),
            ("When should I send a demand letter instead of another reminder?",
             "After a final notice whose pay-by date has passed, when you are ready to take a "
             "further step such as small claims or a collection agency. Sending one as a first "
             "message can damage a relationship over what may be a simple oversight."),
            ("How long should I give the client to pay?",
             "Ten days is the default here. Give enough time for a business to process a "
             "payment, and allow for postage if you send the letter by mail."),
            ("Can I add a late fee to a demand letter?",
             "Only if your contract or invoice terms set one. Enter the fee your agreement states "
             "and the letter adds the amount to date. Late fee rules vary by state and country; "
             "check your local rules."),
            ("Do I need a lawyer to send a demand letter?",
             "Many freelancers send their own. This tool is not legal advice, and if the amount "
             "is large or the client disputes the work, talking to a local lawyer or legal aid "
             "service may be worth it."),
            ("Does this site send the letter or store my details?",
             "No. The letter is written in your browser. The email button only opens your own "
             "mail app with the letter filled in, and you decide whether to send it. Nothing you "
             "type is sent to us or stored."),
        ],
        "related_templates": ["overdue-invoice-email-template", "payment-reminder-email-templates"],
    },
    {
        "slug": "payment-terms-generator",
        "short": "Invoice payment terms generator",
        "card": "Write clear payment terms for your invoices and contracts: net days or due on "
                "receipt, deposit, early payment discount, late fee and payment methods.",
        "title": "Invoice Payment Terms Generator: Examples and Wording (Free)",
        "description": (
            "Free invoice payment terms generator. Pick net 15, net 30 or due on receipt, add a "
            "deposit, early payment discount, your late fee and payment methods, and copy a clean "
            "payment terms block or one line."
        ),
        "h1": "Invoice payment terms generator",
        "intro": [
            "Clear terms make it easier to get paid on time. Choose when payment is due and "
            "what you accept, and get a payment terms block to paste on your invoice or contract, "
            "plus a one-line version for invoice footers.",
        ],
        "app_name": "Late Pay Desk invoice payment terms generator",
        "app_desc": "Writes invoice payment terms wording (net days or due on receipt, deposit, "
                    "early payment discount, late fee and payment methods) from the user's choices, "
                    "in the browser.",
        "explainer_title": "Common invoice payment terms, explained",
        "explainer": [
            "<strong>Due on receipt</strong> means the client should pay as soon as they get the "
            "invoice. It is common for small jobs and one-off clients. In practice, many clients "
            "still take a few days, so follow up promptly.",
            "<strong>Net 15, Net 30, Net 60</strong> mean payment is due 15, 30 or 60 days after "
            "the invoice date. Net 30 is a common default for business clients. Larger companies "
            "sometimes ask for longer terms; agree them before the work starts, not on the invoice.",
            "<strong>2/10 net 30</strong> is an early payment discount: the client may take 2% off "
            "if they pay within 10 days; otherwise the full amount is due in 30 days. Offer one "
            "only if the discount is worth getting paid sooner to you.",
            "<strong>Deposit</strong> means part of the price is paid before work starts, and the "
            "balance is due on the stated terms. It is common for new clients and larger projects.",
            "<strong>Late fee.</strong> A flat fee, monthly interest or both, charged when a "
            "payment is late. Enter your own rate: this tool does not suggest one. A late fee is "
            "easiest to enforce when the client agreed to it before the work started, and some "
            "places limit late fees or interest. This is not legal advice.",
            "Say how to pay, and ask for the invoice number with each payment so you can match it. "
            "When an invoice does go overdue, the <a href=\"/tools/late-fee-calculator/\">late fee "
            "calculator</a> and the <a href=\"/tools/payment-reminder-generator/\">reminder "
            "generator</a> use the same terms.",
        ],
        "faq": [
            ("What should I write for payment terms on an invoice?",
             "State when payment is due (for example, within 30 days of the invoice date), any "
             "deposit, any early payment discount, any late fee you have agreed, and how the "
             "client can pay. Use the same wording on the contract and on every invoice."),
            ("What does net 30 mean on an invoice?",
             "Payment is due 30 days after the invoice date. Some contracts count from the date "
             "the client receives the invoice instead; if yours does, say so in the terms."),
            ("What does 2/10 net 30 mean?",
             "The client may take a 2% discount if they pay within 10 days of the invoice date. "
             "Otherwise the full amount is due within 30 days."),
            ("Is due on receipt better than net 30?",
             "Due on receipt asks for payment straight away, which suits small jobs and new "
             "clients. Net 30 is common with businesses that pay on a monthly cycle. Pick what "
             "your clients can actually meet, then follow up the day after the due date."),
            ("Can I add a late fee to my payment terms?",
             "Yes, if the client agrees to it, ideally in the contract before the work starts. "
             "Use a rate you are allowed to charge where you and the client are; rules vary by "
             "place, and this is not legal advice."),
            ("Does this tool store my terms?",
             "No. The wording is put together in your browser. Nothing you type is sent to us or "
             "stored."),
        ],
        "after_form": "Before you settle the terms, <a href=\"/tools/before-i-start/\">ask the client when their payment clock starts</a> with a free five-question card.",
        "related_templates": ["how-to-ask-client-for-payment", "overdue-invoice-email-template"],
    },
]

# The five questions on the client card. Same codes and wording as QUESTIONS in _src/card.js
# (landing/test/card.test.mjs checks that the built page matches).
CARD_QUESTIONS = [
    {"key": "po", "ask": "Do you need a PO number on invoices?",
     "options": [("y", "Yes"), ("n", "No"), ("dep", "It depends on the job"), ("ns", "Not sure yet")]},
    {"key": "in", "ask": "Which inbox takes invoices?"},
    {"key": "d", "ask": "What day do you usually run payments?",
     "options": [("mon", "Monday"), ("tue", "Tuesday"), ("wed", "Wednesday"), ("thu", "Thursday"),
                 ("fri", "Friday"), ("d1", "1st of the month"), ("d15", "15th of the month"),
                 ("mid-end", "15th and last day"), ("eom", "Last day of the month"),
                 ("var", "No fixed day"), ("ns", "Not sure yet")]},
    {"key": "s", "ask": "When does the payment clock start?",
     "options": [("inv", "Invoice date"), ("rec", "Day the invoice is received"),
                 ("app", "Day the invoice is approved"), ("ns", "Not sure yet")]},
    {"key": "w", "ask": "Who approves invoices?", "hint": "A role, not a person's name.",
     "options": [("lead", "Project lead"), ("head", "Department head"), ("fin", "Finance or accounts"),
                 ("own", "Owner or founder"), ("proc", "Procurement"), ("ns", "Not sure yet")]},
]

# Options for the final notice generator: (key in tools.js NEXT_STEPS, checkbox label).
FINAL_NOTICE_STEPS = [
    ("pause", "Pause further work until the account is settled"),
    ("late-fee", "Apply the late fee in our agreement"),
    ("recovery", "Refer the balance to small claims or a collection service"),
]

FINAL_NOTICE_NOTE = (
    "This is not legal advice. Only state consequences you are prepared and allowed to follow "
    "through on."
)

# Next steps for the demand letter: (key in tools.js DEMAND_STEPS, radio label).
DEMAND_STEPS = [
    ("small-claims", "File a claim in small claims court"),
    ("collections", "Refer the debt to a collection agency"),
    ("pause", "Pause all further work until it is paid"),
]

DEMAND_NOTE = (
    "Not legal advice; small claims limits and late fee rules vary by state and country; "
    "check your local rules."
)

# Payment methods for the payment terms generator: (key in tools.js METHOD_LABELS, label).
PAYMENT_METHODS = [
    ("bank", "Bank transfer"),
    ("card", "Credit or debit card"),
    ("paypal", "PayPal"),
    ("check", "Check"),
]

# Contextual links per template page: [(tool slug, sentence before the link, link text)].
TEMPLATE_TOOL_LINKS = {
    "payment-reminder-email-templates": [
        ("payment-reminder-generator",
         "Want it filled in for you?",
         "Generate a reminder with your client, amount and dates"),
        ("final-notice-letter",
         "Ready for the last one?",
         "Write a final notice letter with your own pay-by date and next steps"),
    ],
    "how-to-ask-client-for-payment": [
        ("payment-reminder-generator",
         "Not sure which tone to use?",
         "The reminder generator picks it from how late the invoice is"),
        ("payment-terms-generator",
         "For the next invoice,",
         "write clear payment terms so the due date is never in doubt"),
    ],
    "overdue-invoice-email-template": [
        ("late-fee-calculator",
         "If your contract sets a late fee,",
         "work out the fee to date with the late fee calculator"),
        ("final-notice-letter",
         "Still unpaid after two reminders?",
         "Generate a final notice before collections"),
    ],
    "missed-payment-promise-email": [
        ("payment-reminder-generator",
         "Enter the promised date in the",
         "payment reminder generator and it writes the missed-promise line for you"),
    ],
    "partial-payment-follow-up-email": [
        ("invoice-follow-up-schedule",
         "Planning when to chase the balance?",
         "Get the reminder dates as a calendar file"),
    ],
}
