# TODO

## Done

- [x] **Lock out after failed verification.** See `app/verification.py`.
- [x] **Set the priority from the category.** See `choose_priority` in `app/tools.py`.
- [x] **Mask personal information in ticket summaries.** See `app/masking.py`.

## Next

- [ ] **Connect the tools to `/chat`.** Use `VerificationSession` for account lookups, never `lookup_account` directly, or the lockout is skipped.
- [ ] **Keep the lockout across sessions.** It is held in memory for one chat session, so starting a new chat or restarting the app clears it. Consider also counting failures per policy.
- [ ] **Mask chat messages and logs too.** Only ticket summaries are masked today. See `kb/en/09-privacy-and-identity-verification.md`.
- [ ] **Close the known masking gaps.** Numbers written as words, and account numbers of 5 or 6 digits with no nearby word such as "account", can be missed or mislabelled.
- [ ] **Confirm two priorities.** The documents give none for `human_requested` and `third_party_access`. Both are `normal` for now.
