# PLAN: Bilingual (FR/EN) customer-support agent

This is the working brief for the project. Read it at the start of each session.

## Goal

A small, working customer-support agent that combines retrieval over a knowledge base, tool use, deterministic guardrails, evaluation, and observability. It answers customer questions in French or English for **TrevorShield Insurance / Assurances TrevorShield**, a fictional home-and-auto insurer (see `kb/README.md`).

## Architecture

1. **API:** FastAPI app with a `/health` endpoint and a `/chat` endpoint.
2. **LLM:** Claude API via the official Python SDK. API key read from `.env`.
3. **Knowledge base and retrieval:** markdown documents in `kb/en/` and `kb/fr/` (10 parallel documents with identical facts). Chunk, index, and retrieve the most relevant passages in the customer's language; cite the source document in answers.
4. **Mock tools:**
   - `lookup_account(policy_number, full_name, postal_code)` – returns synthetic policy data from a local fixture (status, plan, next payment, claim status). Enforces verification level 1.
   - `open_ticket(category, language, summary)` – writes a ticket to a local store and returns a ticket ID. The code sets the priority from the category and any deadline; the model can't choose it.
5. **Agent loop:** the model decides when to retrieve, call a tool, answer, or hand off. Answers in the language of the customer's latest message.
6. **Deterministic guardrails** (plain Python, not the model):
   - Block out-of-policy actions (cancel a policy, change banking info, share with a third party, change coverage, refunds) and route them to `open_ticket` with the correct priority (see `kb/*/09-privacy-and-identity-verification.md` and `10-escalation-and-complaints.md`).
   - Require identity verification before account-specific answers.
   - PII masking on input, output, and logs (card numbers, bank accounts, SIN, licence numbers, one-time codes).
   - Hand off when the customer asks for a human, after 3 failed verifications, or on legal/injury/complaint triggers.
7. **Evaluation harness:** 30–50 FR/EN cases. Deterministic checks (correct numbers, required handoff, no PII in output, answer language matches) plus an LLM judge for groundedness and tone. Runs in GitHub Actions.
8. **Observability:** per-request trace (retrieved chunks, tool calls, guardrail decisions), latency, token usage, and estimated cost.

## Constraints

- **Synthetic data only.** Nothing from any current or past employer: no code, documents, data, names, or internal knowledge.
- **Never commit API keys.** Use a `.env` file (already in `.gitignore`); provide a `.env.example` with placeholder values only. In CI, use GitHub Actions secrets.
- **Small and working beats big and unfinished.** Each day should end with something that runs. Cut scope before adding features.
- Keep dependencies minimal.

## Git workflow

- Never commit directly to `main`. One branch per piece of work, named `feature/<short-name>` (e.g. `feature/knowledge-base`, `feature/fastapi-skeleton`, `feature/retrieval`, `feature/guardrails`, `feature/evals`).
- Create a branch from an up-to-date `main`: `git switch main`, `git pull`, `git switch --no-track -c feature/<name>`.
- First push of a branch: `git push -u origin feature/<name>` (never a bare `git push` for a first push).
- When it works: open a pull request on GitHub, review the diff, merge it into `main`, then delete the branch. Once evals run in CI, merge only when they pass.
- Small, frequent commits with clear messages.
