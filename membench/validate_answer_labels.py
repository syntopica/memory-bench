"""Refuse a question set that labels conversations its corpus does not hold."""

from collections.abc import Sequence

from membench.conversation import Conversation
from membench.question import Question


def validate_answer_labels(
    questions: Sequence[Question], conversations: Sequence[Conversation]
) -> None:
    """Refuse a label that no system could ever return from this corpus.

    Args:
        questions: The labelled question set.
        conversations: The corpus those labels point into.

    Raises:
        ValueError: If a label is not a conversation id of the corpus, which
            would score a miss for every system whatever it returned.
    """
    known = {conversation.conversation_id for conversation in conversations}
    for question in questions:
        for label in question.answer_conversation_ids:
            if label not in known:
                msg = (
                    f"question {question.question_id} labels conversation {label},"
                    " which the corpus does not hold"
                )
                raise ValueError(msg)
