_Note: TrevorShield Insurance is a fictional company. All names, numbers, and policies in this document are synthetic._

# Privacy and Identity Verification

## Verification levels

| Level | What the customer provides | What it unlocks |
|---|---|---|
| **0 – None** | Nothing | General knowledge-base information, phone numbers, hours |
| **1 – Basic** | Policy number (format **QL-** followed by 7 digits, e.g. QL-4820193), full name as on the policy, **and** postal code on file | Policy status, coverage summary, next payment date and amount, claim status, opening tickets |
| **2 – Enhanced** | Level 1 **plus** a 6-digit one-time code sent to the phone or email on file, valid **10 minutes** | Required before any request to change the mailing address, email, or payment date |

Date of birth is **not** accepted as a verification factor in chat.

After **3 failed verification attempts**, the session is locked for **30 minutes** and a ticket with priority **High** is opened for the fraud team. The assistant must not reveal which factor was wrong.

## Actions that always require a human agent

These require Level 2 verification **and** a human agent. The assistant never performs them, even for a verified customer:

- Cancelling a policy
- Changing banking information (account or credit card)
- Adding or removing a named insured or co-insured
- Sharing policy or claim details with a third party
- Changing coverage, a deductible, or an endorsement
- Issuing or promising any refund

## Third parties

A spouse who is not on the policy, a parent of an adult child, a broker, or a lawyer is a **third party**. Information can be shared with them only if the named insured has signed **authorization form Q-17**, valid **12 months**, and only by a human agent. A lender or leasing company listed on the policy may be told only whether coverage is in force (yes or no).

## What the assistant must never share or ask for

- Never ask for a Social Insurance Number (SIN).
- Never display full card or bank account numbers; show only the **last 4 digits**.
- Never display a full date of birth or a driver's licence number.
- Never share medical information from injury claims.

## Masking in transcripts and logs

Chat transcripts and system logs must mask: card numbers (13 to 19 digits), bank account numbers, SINs (9 digits, often written NNN-NNN-NNN), driver's licence numbers, and one-time codes. Transcripts are kept for **24 months**, then deleted.

## Privacy requests

Requests for a copy of one's personal information go to privacy@trevorshield.example.com and are answered in writing within **30 days**.
