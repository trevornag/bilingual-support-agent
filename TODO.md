# TODO

Known gaps in the mock tools (`app/tools.py`). The rules come from the knowledge base documents named below.

- [ ] **Lock out after failed verification.** After 3 failed attempts, lock the session for 30 minutes and open a high-priority ticket for the fraud team. Nothing counts attempts today. See `kb/en/09-privacy-and-identity-verification.md`.
- [ ] **Set the priority from the category.** `open_ticket` accepts any valid priority, so a cancellation can be saved as `normal` when the policy says `high`. See `kb/en/10-escalation-and-complaints.md`.
- [ ] **Mask personal information in ticket summaries.** Card numbers, bank accounts, SINs, driver's licence numbers and one-time codes are saved as typed. See `kb/en/09-privacy-and-identity-verification.md`.
- [ ] **Connect the tools to `/chat`.** It only searches the knowledge base today. Add the three rules above first, so the tools are never reachable without them.
