"""prompt builders."""

from textwrap import dedent


def build_question_prompt(
    role: str,
    difficulty: str,
    background: str,
    previous_summary: str,
    previous_questions: list[str],
) -> str:
    """build question prompt."""

    questions_block = "\n".join(f"- {item}" for item in previous_questions) or "- None"

    return dedent(
        f"""
        You are a specialized technical interviewer.

        Candidate role target: {role}
        Current difficulty level: {difficulty}
        Candidate background/resume details:
        {background}

        Previous interview summary:
        {previous_summary}

        Questions that were already asked (do not repeat or paraphrase these):
        {questions_block}

        Generate exactly one next interview question in JSON:
        {{
          "question": "...",
          "topic": "...",
          "difficulty": "Easy|Medium|Hard",
          "reasoning": "short explanation of why this question follows naturally"
        }}

        Constraints:
        - The question must be specific to the target role.
        - It must align with the current difficulty, but can include a slight step up/down only if warranted by context.
        - It must logically follow from prior candidate performance.
        - It must not repeat prior questions.
        - Keep question concise and clear.
        """
    ).strip()


def build_evaluation_prompt(role: str, question: str, answer: str) -> str:
    """build eval prompt."""

    return dedent(
        f"""
        You are an expert interviewer evaluating a candidate for role: {role}

        Evaluate the candidate response for the given question.

        Question:
        {question}

        Candidate Answer:
        {answer}

        Return ONLY valid JSON in this exact shape:
        {{
          "score": 0,
          "feedback": "...",
          "strengths": ["..."],
          "improvements": ["..."],
          "follow_up_focus": "what to probe next"
        }}

        Rules:
        - score must be an integer from 0 to 10.
        - feedback must be actionable and specific.
        - strengths and improvements must each include at least 2 bullet points.
        - improvements should prioritize missing technical depth, correctness, structure, and communication clarity.
        - if answer is incorrect, explain the correction briefly in feedback.
        """
    ).strip()
