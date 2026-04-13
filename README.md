# AI Interview Prep CLI

simple terminal app for mock interviews. it asks questions, saves answers, and keeps score.

## project
- `cli/main.py` starts the interview
- `cli/health_check.py` checks if configured AI apis are working
- `services/interview_service.py` handles db save and flow
- `agents/` has question, eval, and orchestrator agents
- `llm_providers/` has provider calls + fallback manager
- `db/` has models and connection setup

## setup
1. create a virtual env:
	- `python3 -m venv .venv`
2. activate it:
	- `source .venv/bin/activate`
3. install the packages:
	- `pip install -r requirements.txt`
4. check your `.env` file:
	- make sure `DATABASE_URL` points to your local postgres db
	- set api keys and model names for providers you want to use
	- set `LLM_PROVIDER_ORDER` like `gemini,openai,claude`
5. start the app:
	- `python cli/main.py`
6. optional api check:
	- `python cli/health_check.py`

db url example:
`DATABASE_URL=postgresql+psycopg2://interview_user:interview_pass@localhost:5432/interview_platform_local`

## notes
- local postgres only
- if providers fail (quota/key), app falls back to local question/eval path
- output can vary depending on model + quota status
