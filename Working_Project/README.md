# AI Startup Intelligence and Market Analysis Using Large Language Models

A web application that evaluates a startup idea, or helps you find one. It reads a description with NLP, compares it with 6,375 real companies,
calculates a feasibility score from six areas, writes insights with a language model when one is connected, and produces a PDF report.

## What you need

- Python 3.10 or newer
- Node.js 20.19 or newer (only to change or rebuild the website; a built copy is included)
- No API key is needed to start. See "Connect an AI model" to use one.

## Start it (one command)

Windows: double-click `run.bat`. Mac or Linux: `bash run.sh`.

The first start creates a virtual environment, installs the Python packages and trains the text models, which takes a few minutes.
Then open <http://127.0.0.1:8000>.

## Start it by hand

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

To work on the website with live reload, keep the backend running and, in a second terminal:

```bash
cd frontend
npm install
npm run dev                       # open http://localhost:5173
npm run build                     # updates the copy that the backend serves
```

API documentation is at <http://127.0.0.1:8000/docs>.

## Connect an AI model

1. Copy `backend/.env.example` to `backend/.env`.
2. Fill in one or more keys: `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`. For Ollama set `OLLAMA_BASE_URL`.
3. Restart the backend, open **AI models and data** and press **Test connection**.

Models are tried in the order of `LLM_ORDER`. If one fails, the next is used. If all fail, a rule-based writer is used and the text is labelled
"Rule-based". Providers retire models often: if a test says the model does not exist, put a current name in the matching `_MODEL` line.

Without any key you can try a very small built-in model with `pip install -r requirements-local-llm.txt` and `LOCAL_LLM_ENABLED=true`.
It shows how the AI path works, but its writing is weak and the checks reject most of it.

Never share your `.env` file.

## Where facts come from

| Label | Meaning |
|---|---|
| Dataset | Counted from the bundled company file or World Bank file |
| Live | Fetched when you press "Fetch live data" (Hacker News search, World Bank API) |
| Your description, Your inputs | What you typed |
| Rule, Score | Fixed rules in the application |
| AI | Written by a language model from the evidence, with unsupported figures, names and links removed |

The company data is the public Y Combinator directory through <https://github.com/yc-oss/api> (snapshot 29 December 2026). It covers one accelerator
and leans towards the United States and technology, so local competitors may be missing. That repository states no licence, so check its terms
before any commercial use. GDP and population are World Bank data (CC BY 4.0). Refresh both with `python scripts/build_dataset.py`.

The feasibility score is decision support. In our own test it was only weakly related to whether real companies survived (AUC 0.575), so do not read it as a prediction.

## Folders

```
backend/app/routers      API endpoints
backend/app/services     NLP, market, competitors, scoring, insights, PDF, assistant, discovery
backend/app/services/llm Provider adapters, routing, grounding checks, tasks
backend/data             Bundled datasets and 30 example ideas
backend/tests            44 automated tests
backend/experiments      Scripts and results behind the report and papers
backend/var              Created at run time: database and trained models
frontend/src             React website
```

## Tests and experiments

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
python experiments/run_experiments.py          # about 3 minutes
python experiments/run_experiments.py --llm    # needs requirements-local-llm.txt, about 30 minutes
```

## Use MySQL instead of SQLite

`pip install -r requirements-mysql.txt`, create an empty database, and set `DATABASE_URL` in `.env` (an example is in the file). Tables are created at start.

## Common problems

- **Port 8000 is in use**: start with `--port 8001` and open that address.
- **"The server could not be reached"**: the backend is not running, or is still training on its first start.
- **Live data shows an error**: the computer is offline or a firewall blocks the site. Everything else keeps working.
