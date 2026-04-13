"""cli entry file."""

from __future__ import annotations

from pathlib import Path
import sys

# allow direct run
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from db.connection import get_db_session
from services.interview_service import InterviewService


def prompt_non_empty(label: str) -> str:
    """ask until non empty."""

    while True:
        value = input(label).strip()
        if value:
            return value
        print("Input cannot be empty. Please try again.")


def run_cli() -> None:
    """run interview in terminal."""

    print("=" * 60)
    print("AI Interview Preparation Platform")
    print("Type 'exit' during answers to end the session early.")
    print("=" * 60)

    with get_db_session() as db:
        service = InterviewService(db)
        service.initialize_database()

        name = prompt_non_empty("Your name: ")
        email = input("Email (optional): ").strip() or None
        role = prompt_non_empty("Target role (e.g., Backend Engineer, AI Engineer): ")
        background = prompt_non_empty("Paste your resume/background summary: ")

        while True:
            q_count_raw = input("Number of questions (default 5, max 10): ").strip()
            if not q_count_raw:
                question_count = 5
                break
            if q_count_raw.isdigit() and 1 <= int(q_count_raw) <= 10:
                question_count = int(q_count_raw)
                break
            print("Please enter an integer between 1 and 10.")

        user = service.create_or_get_user(name=name, email=email, background=background)
        session, state = service.start_session(user=user, role=role)

        print(f"\nSession #{session.id} started for role: {role}\n")

        asked = 0
        while asked < question_count:
            question = service.ask_question(state)
            asked += 1

            print(f"Question {asked}/{question_count} [{state.difficulty.value}]")
            print(question.content)
            answer = prompt_non_empty("Your answer: ")
            if answer.lower() == "exit":
                print("Session ended early.")
                break

            _, feedback = service.submit_answer(state=state, question=question, answer_text=answer)

            print("\nFeedback")
            print(f"- Score: {state.scores[-1]:.1f}/10")
            print(f"- Strengths:\n{feedback.strengths}")
            print(f"- Improvements:\n{feedback.improvements}")
            print(f"- Notes: {feedback.feedback_text}")
            print(f"- Next difficulty: {state.difficulty.value}\n")

        summary = service.end_session(state)

        print("=" * 60)
        print("Session Summary")
        print(f"Role: {summary['role']}")
        print(f"Questions asked: {summary['questions_asked']}")
        print(f"Total score: {summary['total_score']}")
        print(f"Average score: {summary['average_score']}")
        print(f"Final difficulty: {summary['final_difficulty']}")
        print("=" * 60)


if __name__ == "__main__":
    run_cli()
