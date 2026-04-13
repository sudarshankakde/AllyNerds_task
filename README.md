# AI Interview Prep CLI

CLI app for mock technical interviews. It generates questions, evaluates answers, stores session data in PostgreSQL, and prints feedback in the terminal.

## Setup Instructions

1. Create and activate a virtual environment.

	```powershell
	python -m venv .venv
	.\.venv\Scripts\Activate.ps1
	```

2. Install dependencies.

	```powershell
	pip install -r requirements.txt
	```

3. Configure environment variables.

	Copy [.env.example](.env.example) to [.env](.env) and set at least:

	```dotenv
	DATABASE_URL=postgresql+psycopg2://interview_user:interview_pass@localhost:5432/interview_platform_local
	OPENAI_API_KEY=...
	CLAUDE_API_KEY=...
	GEMINI_API_KEY=...
	LLM_PROVIDER_ORDER=gemini,openai,claude
	```

4. Make sure PostgreSQL is running and the database exists.

	The app expects a local PostgreSQL instance by default. The schema is in [db/schema.sql](db/schema.sql).

5. Start the CLI.

	```powershell
	python .\cli\main.py
	```

6. Optional health check for configured AI providers.

	```powershell
	python .\cli\health_check.py
	```

## Architecture Overview

The project is organized as a small layered CLI application:

- [cli/main.py](cli/main.py) handles terminal input/output and drives the interview loop.
- [services/interview_service.py](services/interview_service.py) coordinates database writes and session lifecycle operations.
- [agents/](agents) contains the orchestration, question generation, and evaluation logic.
- [llm_providers/](llm_providers) wraps provider-specific API calls and fallback selection.
- [db/connection.py](db/connection.py) creates the SQLAlchemy engine and sessions.
- [db/models.py](db/models.py) defines the ORM entities used by the app.
- [db/schema.sql](db/schema.sql) documents the relational schema.

The runtime flow is:

1. The CLI starts a DB session.
2. `InterviewService` creates or loads the user and starts a session.
3. The orchestrator builds a question prompt and asks an LLM provider for the next question.
4. The user answers in the terminal.
5. The evaluator scores the answer and returns feedback.
6. The session summary is updated and displayed at the end.

## Database Schema

The database is normalized around five tables:

- `users`: interview candidates, including optional email and background summary.
- `interview_sessions`: one interview run per user and role, plus rolling score and difficulty state.
- `questions`: each generated question tied to a session.
- `answers`: each candidate response tied to a question, session, and user.
- `feedback`: one feedback record per answer.

Key relationships:

- `users.id -> interview_sessions.user_id`
- `interview_sessions.id -> questions.session_id`
- `interview_sessions.id -> answers.session_id`
- `questions.id -> answers.question_id`
- `users.id -> answers.user_id`
- `answers.id -> feedback.answer_id`

Important constraints from [db/schema.sql](db/schema.sql):

- `users.email` is unique when provided.
- `feedback.answer_id` is unique, so each answer has exactly one feedback record.
- `difficulty_level` is an enum with `Easy`, `Medium`, and `Hard`.
- Score aggregates live on `interview_sessions` for quick summary reporting.

## Prompt Design Approach

Prompt construction is split into two focused builders in [prompts/prompts.py](prompts/prompts.py):

- `build_question_prompt()` asks the LLM for exactly one next interview question in JSON.
- `build_evaluation_prompt()` asks the LLM to score an answer and return structured feedback in JSON.

Design goals:

- Keep outputs machine-readable by forcing JSON responses.
- Feed the model only the context it needs: role, background, prior summary, previous questions, current answer.
- Prevent question repetition by explicitly listing already asked questions.
- Make the interview adaptive by passing current difficulty and prior performance into the prompt.
- Keep feedback actionable by requiring strengths, improvements, and a short follow-up focus.

## Assumptions and Limitations

- The app is a CLI tool, not a web application.
- PostgreSQL is the intended database; the schema is designed for local Postgres usage.
- The prompt layer assumes the selected LLM returns valid JSON. If a provider returns malformed JSON, downstream handling depends on the agent code.
- Provider output can vary by model version, quota, and API behavior.
- The interview flow is geared toward technical interview practice, not a full ATS or grading platform.
- Session state is stored in the database, but the app does not currently support multi-user concurrent orchestration beyond the standard SQLAlchemy session model.
- The repository currently falls back to local SQLite if PostgreSQL is unavailable, which is useful for local development but may differ from production behavior.
