# bilingual-support-agent
Bilingual (FR/EN) customer-support AI agent in Python: retrieval, tools, deterministic guardrails, and an evaluation harness in CI. Synthetic data only. This is purely for my experimentation.

## Run it locally

Requires Python 3.12 or later. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Create a file named `.env` in the project root with your Claude API key. Git ignores this file.

```
ANTHROPIC_API_KEY=your-api-key-here
```

To use a model other than the default (`claude-opus-5-6`), also set `ANTHROPIC_MODEL`.

Start the server, then try it at http://127.0.0.1:8000/docs:

```powershell
uvicorn app.main:app --reload
```

- `GET /health` returns the number of documents loaded in each language.
- `POST /chat` with `{"message": "Bonjour!"}` returns Claude's reply. It doesn't use the knowledge base yet.

Run the tests, which need no API key or network access:

```powershell
pytest
```
