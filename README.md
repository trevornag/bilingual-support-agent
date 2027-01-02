# bilingual-support-agent
Bilingual (FR/EN) customer-support AI agent in Python: retrieval, tools, deterministic guardrails, and an evaluation harness in CI. Synthetic data only. This is purely for my experimentation.

## Run it locally

Requires Python 3.12 or later. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

**No API key is needed.** Without one, the app runs in demo mode: it finds the policy section that best matches the question and returns it word for word, labelled as a demo. It makes no API calls and costs nothing.

For answers written by Claude, create a file named `.env` in the project root with an API key. API usage is billed. Git ignores this file.

```
ANTHROPIC_API_KEY=your-api-key-here
```

To use a model other than the default (`claude-opus-5-6`), also set `ANTHROPIC_MODEL`.

Start the server, then try it at http://127.0.0.1:8000/docs:

```powershell
uvicorn app.main:app --reload
```

- `GET /health` returns the mode (`demo` or `live`) and the number of documents loaded in each language.
- `POST /chat` with `{"message": "Quelle est la franchise pour un dégât d'eau?"}` returns the reply, the detected language, and the policy sections that the search found.

The search ranks sections by matching words (BM25), with a small synonym table. It can miss questions phrased very differently from the documents.

Two mock tools are in `app/tools.py`: `lookup_account` checks a customer's identity and returns made-up policy data, and `open_ticket` saves a ticket to a local file. `/chat` doesn't use them yet.

Three rules are enforced in ordinary code, not by the AI model:

- **Lockout** (`app/verification.py`): 3 failed identity checks lock account lookups for 30 minutes and open a ticket for the fraud team.
- **Ticket priority** (`app/tools.py`): set from the category and any deadline. The caller can't choose it.
- **Masking** (`app/masking.py`): card, bank account, SIN, driver's licence and one-time code numbers are removed from ticket summaries before they are saved.

Run the tests, which need no API key or network access:

```powershell
pytest
```
