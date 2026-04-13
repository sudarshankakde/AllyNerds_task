"""answer eval agent."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from prompts.prompts import build_evaluation_prompt
from utils.helpers import parse_json_safely
from llm_providers.manager import call_with_fallback


@dataclass
class EvaluationResult:
    """eval result object."""
    
    score: int
    feedback: str
    strengths: list[str]
    improvements: list[str]
    follow_up_focus: str


def evaluate_with_llm(
    role: str,
    question: str,
    answer: str,
) -> Optional[EvaluationResult]:
    """try llm eval first."""
    # build prompt
    prompt = build_evaluation_prompt(role=role, question=question, answer=answer)
    
    # low temp keeps score a bit stable
    response = call_with_fallback(prompt, temperature=0.2)
    
    if not response:
        return None
    
    try:
        # parse json from model
        payload = parse_json_safely(response.content)
        
        # clamp score
        score = int(max(0, min(10, payload.get("score", 5))))
        
        # basic defaults
        strengths = payload.get("strengths", ["Clear communication.", "Relevant examples."])
        improvements = payload.get("improvements", ["Add more technical depth.", "Quantify outcomes."])
        
        return EvaluationResult(
            score=score,
            feedback=payload.get("feedback", "Good answer with room for improvement."),
            strengths=[str(item) for item in strengths],
            improvements=[str(item) for item in improvements],
            follow_up_focus=payload.get("follow_up_focus", "Probe implementation trade-offs."),
        )
    except Exception:
        # if parse fails, fallback later
        return None


def get_fallback_evaluation(answer: str) -> EvaluationResult:
    """small local fallback eval."""
    # count words
    text = answer.strip()
    length = len(text.split())
    
    # quick scoring rule
    if length < 20:
        score = 4
    elif length < 60:
        score = 6
    else:
        score = 8
    
    return EvaluationResult(
        score=score,
        feedback="Answer quality estimated with fallback rubric. Provide concrete architecture choices, trade-offs, and measurable outcomes.",
        strengths=[
            "Provided a direct response to the question.",
            "Maintained understandable structure.",
        ],
        improvements=[
            "Include deeper technical details and constraints.",
            "Add evidence, metrics, or specific implementation examples.",
        ],
        follow_up_focus="Ask for deeper reasoning behind design decisions.",
    )


def evaluate_answer(
    role: str,
    question: str,
    answer: str,
) -> EvaluationResult:
    """main eval entry."""
    # try llm first
    result = evaluate_with_llm(role, question, answer)
    if result:
        return result
    
    # fallback if provider fails
    return get_fallback_evaluation(answer)
