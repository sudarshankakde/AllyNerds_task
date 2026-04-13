"""question agent."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Optional

from prompts.prompts import build_question_prompt
from utils.helpers import parse_json_safely
from llm_providers.manager import call_with_fallback, get_active_providers
from llm_providers.base import LLMResponse


@dataclass
class QuestionResult:
    """result data."""
    
    question: str
    topic: str
    difficulty: str
    reasoning: str


def generate_question_with_llm(
    role: str,
    difficulty: str,
    background: str,
    previous_summary: str,
    previous_questions: list[str],
) -> Optional[QuestionResult]:
    """try generate q from llm."""
    # build prompt
    prompt = build_question_prompt(
        role=role,
        difficulty=difficulty,
        background=background,
        previous_summary=previous_summary,
        previous_questions=previous_questions,
    )
    
    # call with fallback chain
    response = call_with_fallback(prompt, temperature=0.3)
    
    if not response:
        return None
    
    try:
        # parse json payload
        payload = parse_json_safely(response.content)
        return QuestionResult(
            question=payload.get("question", ""),
            topic=payload.get("topic", "General"),
            difficulty=payload.get("difficulty", difficulty),
            reasoning=payload.get("reasoning", ""),
        )
    except Exception:
        # parsing failed
        return None


def normalize_question(question: str) -> str:
    """normalize text for duplicate check."""
    # lower + trim
    lowered = question.strip().lower()
    # remove punctuation
    lowered = re.sub(r"[^a-z0-9\s]", "", lowered)
    # clean spacing
    return re.sub(r"\s+", " ", lowered)


def is_repeated_question(question: str, normalized_history: set[str]) -> bool:
    """true if question already asked."""
    return normalize_question(question) in normalized_history


def extract_focus_terms(text: str) -> list[str]:
    """get few keywords from text."""
    # common stop words
    stopwords = {
        "the", "and", "for", "with", "that", "this", "from", "into", "about",
        "your", "have", "has", "been", "were", "when", "what", "where", "which",
        "would", "could", "should", "their", "there", "them", "then", "than",
        "also", "over", "under", "using", "used", "across", "through", "because",
        "while", "after", "before", "during", "role", "candidate", "interview",
        "question", "answers", "score", "easy", "medium", "hard",
    }
    
    # pull tokens
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", text.lower())
    seen: set[str] = set()
    terms: list[str] = []
    
    # keep uniq terms only
    for token in tokens:
        if token in stopwords or token in seen:
            continue
        seen.add(token)
        terms.append(token)
        if len(terms) >= 8:
            break
    
    return terms


def build_dynamic_fallback_question(
    role: str,
    difficulty: str,
    previous_questions: list[str],
    background: str,
    previous_summary: str,
) -> QuestionResult:
    """fallback q builder if llm is down."""
    # combine text for context
    context_blob = f"{background} {previous_summary}".strip()
    focus_terms = extract_focus_terms(context_blob)
    primary_focus = focus_terms[0] if focus_terms else "a recent project"
    
    # templates by difficulty
    templates_by_difficulty = {
        "Easy": [
            # easy level
            "For the {role} position, explain your hands-on work with {focus} and the concrete impact you made.",
            "How did you get started with {focus}, and what practical lessons would you apply in a new team?",
            "Describe a real task involving {focus} where you had to debug or unblock progress step by step.",
            "Tell me about a deliverable tied to {focus}: your approach, your contribution, and outcome.",
        ],
        "Medium": [
            # medium level
            "Design an approach for {focus} in a production {role} environment, including trade-offs and constraints.",
            "If a system using {focus} degraded under load, how would you diagnose bottlenecks and stabilize it?",
            "Walk through an implementation plan for {focus} that balances reliability, performance, and maintainability.",
            "How would you validate architecture decisions around {focus} using metrics, testing, and rollback strategy?",
        ],
        "Hard": [
            # hard level
            "Architect a resilient large-scale solution centered on {focus}; justify consistency, latency, and failure-recovery trade-offs.",
            "Given ambiguous requirements around {focus}, how would you lead design decisions across teams and de-risk execution?",
            "How would you prevent cascading failures in a distributed system where {focus} is a critical path dependency?",
            "Design a multi-region strategy for {focus}, including data correctness guarantees and incident response workflows.",
        ],
    }
    
    # default to easy if bad value
    templates = templates_by_difficulty.get(difficulty, templates_by_difficulty["Easy"])
    
    # normalized asked list
    normalized_history = {normalize_question(item) for item in previous_questions}
    
    # build candidates
    candidates: list[str] = []
    terms_for_rotation = focus_terms[:5] if focus_terms else [primary_focus]
    
    # format each template
    for term in terms_for_rotation:
        for template in templates:
            candidates.append(template.format(role=role, focus=term))
    
    # add adaptive ones
    asked_count = len(previous_questions)
    
    # always keep a followup option
    candidates.append(
        f"Based on your previous answers, what would you improve next in your {role} approach to {primary_focus}, and why?"
    )
    
    # extra if enough rounds
    if asked_count >= 2:
        candidates.append(
            f"Build on your earlier response: what trade-off did you underemphasize in {primary_focus}, and how would you address it now?"
        )
    
    # pick first non duplicate
    chosen = next(
        (q for q in candidates if normalize_question(q) not in normalized_history),
        # last fallback
        f"For this {role} interview, choose one complex challenge from your background and explain "
        "its architecture trade-offs, risk mitigation, and measurable impact.",
    )
    
    return QuestionResult(
        question=chosen,
        topic="Dynamic Context Fallback",
        difficulty=difficulty,
        reasoning="Fallback generated dynamically from role, resume context, and interview progress.",
    )


def get_next_question(
    role: str,
    difficulty: str,
    background: str,
    previous_summary: str,
    previous_questions: list[str],
) -> QuestionResult:
    """Get next question with fallback."""
    # no providers set, go straight to fallback
    if not get_active_providers():
        return build_dynamic_fallback_question(
            role=role,
            difficulty=difficulty,
            previous_questions=previous_questions,
            background=background,
            previous_summary=previous_summary,
        )

    # Build set of normalized previous questions for duplicate detection
    normalized_history = {normalize_question(item) for item in previous_questions}
    
    # Try LLM once (avoid noisy retries when provider quota is exceeded)
    result = generate_question_with_llm(
        role=role,
        difficulty=difficulty,
        background=background,
        previous_summary=previous_summary,
        previous_questions=previous_questions,
    )

    # Use LLM result if valid and not repeated
    if result and result.question and not is_repeated_question(result.question, normalized_history):
        return result
        
    # All LLM attempts failed or returned repeated question, use dynamic fallback
    return build_dynamic_fallback_question(
        role=role,
        difficulty=difficulty,
        previous_questions=previous_questions,
        background=background,
        previous_summary=previous_summary,
    )
