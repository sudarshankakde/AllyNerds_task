"""service funcs for db + flow."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.orchestrator import ask_next_question, evaluate_and_progress, get_session_summary, SessionState
from db.models import Answer, Base, Feedback, InterviewSession, Question, User


class InterviewService:
    """main app service."""

    def __init__(self, db_session: Session) -> None:
        self.db = db_session

    def initialize_database(self) -> None:
        """create tables if missing."""
        
        Base.metadata.create_all(bind=self.db.get_bind())


    def create_or_get_user(self, name: str, email: str | None, background: str) -> User:
        """find user by email else make one."""

        user = None
        if email:
            user = self.db.scalar(select(User).where(User.email == email))

        if user:
            user.name = name
            user.background = background
            return user

        user = User(name=name, email=email, background=background)
        self.db.add(user)
        self.db.flush()
        return user

    def start_session(self, user: User, role: str) -> tuple[InterviewSession, SessionState]:
        """start interview session + state."""

        session = InterviewSession(user_id=user.id, role=role)
        self.db.add(session)
        self.db.flush()

        state = SessionState(
            session_id=session.id,
            user_id=user.id,
            role=role,
            background=user.background,
            difficulty=session.current_difficulty,
        )
        return session, state

    def ask_question(self, state: SessionState) -> Question:
        """ask next q and save it."""

        payload = ask_next_question(state)
        question = Question(
            session_id=state.session_id,
            content=payload["question"],
            topic=payload.get("topic", "General"),
            difficulty=state.difficulty,
        )
        self.db.add(question)
        self.db.flush()
        return question

    def submit_answer(self, state: SessionState, question: Question, answer_text: str) -> tuple[Answer, Feedback]:
        """score answer and save feedback."""

        evaluation_payload = evaluate_and_progress(state, question.content, answer_text)
        
        # pull values from eval payload
        score = evaluation_payload.get("score", 5.0)
        strengths = evaluation_payload.get("strengths", [])
        improvements = evaluation_payload.get("improvements", [])
        feedback_text = evaluation_payload.get("feedback", "")

        answer = Answer(
            session_id=state.session_id,
            question_id=question.id,
            user_id=state.user_id,
            content=answer_text,
            score=float(score),
        )
        self.db.add(answer)
        self.db.flush()

        feedback = Feedback(
            answer_id=answer.id,
            strengths="\n".join(strengths) if strengths else "",
            improvements="\n".join(improvements) if improvements else "",
            feedback_text=feedback_text,
        )
        self.db.add(feedback)

        session = self.db.get(InterviewSession, state.session_id)
        if session:
            session.total_score = sum(state.scores)
            session.question_count = len(state.questions)
            session.average_score = session.total_score / max(1, session.question_count)
            session.current_difficulty = state.difficulty
            session.updated_at = datetime.utcnow()

        return answer, feedback

    def end_session(self, state: SessionState) -> dict[str, float | int | str]:
        """close session and return summary."""

        session = self.db.get(InterviewSession, state.session_id)
        if session:
            session.ended_at = datetime.utcnow()
            session.updated_at = datetime.utcnow()

        return get_session_summary(state)
