# TheConclusion

A multi-agent AI idea validator for developers and CS students. Five agents debate an idea using real web
evidence, then deliver a verdict, a criteria scorecard, and the cheapest test to run next.

> This is a structured critique, not a prediction of startup success.

## Quickstart (no API keys needed)

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # MOCK_MODE=true by default
pytest -q
python -m scripts.run_debate "Release checklist bot" "A bot that turns release checklists into PR checks."
uvicorn app.main:app --reload   # API docs at http://localhost:8000/docs
```

Frontend: `cd frontend && npm install && npm run dev` (http://localhost:5173).
Or run everything in mock mode: `docker compose up`.

## Real models

Set `MOCK_MODE=false` and fill `GROQ_API_KEY` and `GEMINI_API_KEY` in `backend/.env`.

## Evaluation results

_TODO: paste the table from `python -m eval.analyze` here, plus one honest takeaway._

## Privacy

Free-tier providers may use prompts to improve their products (Gemini's free tier may do so and humans may
review prompts). Do not paste confidential ideas.

## Limitations

- Structured critique, not a prediction.
- Same-family model bias (debaters share a model family).
- Free-tier rate limits and changing provider terms.
- Small evaluation sample.
- Search and page sources can block, change, or be incomplete.
