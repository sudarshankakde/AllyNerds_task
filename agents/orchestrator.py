"""orchestrator for interview flow."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from agents.evaluation_agent import evaluate_answer
from agents.question_agent import get_next_question
from db.models import DifficultyLevel
from utils.helpers import adjust_difficulty, summarize_history


@dataclass
class SessionState:
    """runtime state in memory."""

    session_id: int
    user_id: int
    role: str
    background: str
    difficulty: DifficultyLevel = DifficultyLevel.EASY
    questions: list[str] = field(default_factory=list)
    scores: list[float] = field(default_factory=list)
    follow_up_focus: str = ""
    started_at: datetime = field(default_factory=datetime.utcnow)


def ask_next_question(state: SessionState) -> dict[str, str]:
    """get next q + update state."""
    # summary of previous rounds
    summary = summarize_history(state.questions, state.scores)
    
    # add followup hint if any
    if state.follow_up_focus:
        summary = f"{summary} Follow-up focus: {state.follow_up_focus}."
    
    # ask question agent
    result = get_next_question(
        role=state.role,
        difficulty=state.difficulty.value,
        background=state.background,
        previous_summary=summary,
        previous_questions=state.questions,
    )
    
    # save in state
    question_text = result.question.strip()
    state.questions.append(question_text)
    
    return {
        "question": question_text,
        "topic": result.topic,
        "difficulty": result.difficulty,
        "reasoning": result.reasoning,
    }


def evaluate_and_progress(state: SessionState, question: str, answer: str) -> dict:
    """eval answer + move state."""
    # get evaluation
    evaluation = evaluate_answer(state.role, question, answer)
    
    # update state
    state.scores.append(float(evaluation.score))
    state.follow_up_focus = evaluation.follow_up_focus
    
    # update difficulty
    state.difficulty = adjust_difficulty(current=state.difficulty, score=evaluation.score)
    
    return {
        "score": evaluation.score,
        "feedback": evaluation.feedback,
        "strengths": evaluation.strengths,
        "improvements": evaluation.improvements,
        "follow_up_focus": evaluation.follow_up_focus,
    }


def get_session_summary(state: SessionState) -> dict[str, float | int | str]:
    """small summary dict."""
    total_questions = len(state.questions)
    total_score = sum(state.scores)
    # avoid zero div
    average_score = total_score / total_questions if total_questions else 0.0
    
    return {
        "role": state.role,
        "questions_asked": total_questions,
        "total_score": round(total_score, 2),
        "average_score": round(average_score, 2),
        "final_difficulty": state.difficulty.value,
    }
