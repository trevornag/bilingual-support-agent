# Knowledge base: TrevorShield Insurance / Assurances TrevorShield

**All data in this folder is synthetic.** TrevorShield Insurance (Assurances TrevorShield) is a fictional home-and-auto insurer invented for this project. Every person, phone number (1-800-555-01xx), email, URL (`trevorshield.example.com`), policy number, and policy rule is made up. Nothing here comes from a real insurer or employer.

## Layout

- `en/` – English documents
- `fr/` – French (Quebec) documents

The EN and FR folders contain **parallel versions of the same 10 documents, with the same file names and identical facts** (amounts, deadlines, percentages, hours, phone numbers). The French is written as natural Quebec French, not a word-for-word translation. Number formatting follows each language's convention (`$1,000` / `1 000 $`, `8:00` / `8 h`), so evaluation checks should normalize numbers before comparing.

## Documents

| File | Summary |
|---|---|
| `01-auto-coverage.md` | Three auto plans (Essential, Plus, Prestige), collision/comprehensive/glass deductibles, accident forgiveness, rideshare and other exclusions. |
| `02-home-coverage.md` | Home coverage amounts, $1,000 standard deductible vs separate water and earthquake deductibles, theft sub-limits, discounts, vacancy rule. |
| `03-filing-a-claim.md` | How to report a claim, deadlines (auto 7 days, home 30 days, theft 48 hours), proof of loss, required documents, adjuster response times. |
| `04-roadside-assistance.md` | Roadside coverage by plan, towing distance and service-call limits, included services, response times, exclusions. |
| `05-billing-and-payments.md` | Payment options, multi-policy discount, grace period, late and reinstatement fees, billing disputes, banking-change restrictions. |
| `06-cancellation-and-refunds.md` | Who can cancel, 10-day cooling-off, $75 fee and waivers, refund timing, insurer-initiated cancellation notice periods. |
| `07-adding-driver-or-vehicle.md` | 14-day automatic coverage for new vehicles, 30-day deadline to declare drivers, required information, young-driver rules, who can request changes. |
| `08-water-damage.md` | $2,500 water deductible, what the base policy covers, sewer backup and overland water endorsements, gradual-leak, water-heater and freezing exclusions. |
| `09-privacy-and-identity-verification.md` | Verification levels 0–2, actions that always need a human agent, third-party authorization, what must never be shared, PII masking rules. |
| `10-escalation-and-complaints.md` | Contact hours, when the assistant must hand off, ticket priorities and response times, language rule, complaints process. |

## Notes for evaluation

Several facts are deliberately close to facts in other documents so retrieval and grounding mistakes show up in evals, for example:

- Auto collision deductible ($500) vs home standard deductible ($1,000) vs water deductible ($2,500)
- Auto claim deadline (7 days) vs home claim deadline (30 days) vs theft (48 hours)
- New vehicle (14 days) vs new driver (30 days)
- Multi-policy discount: 10% on auto vs 15% on home
- Towing 100 km (Plus) vs 200 km (Prestige); claims line (0142) vs roadside line (0177) vs customer service (0110)
- Vacancy (30 days) vs freezing absence rule (4 days, Nov 1–Apr 15)

Documents 05, 06, 09, and 10 define the actions the assistant must never perform (cancel a policy, change banking information, share details with a third party, change coverage, issue refunds). These drive the deterministic guardrails.
