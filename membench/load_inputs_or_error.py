"""Read a run's corpus and questions, or explain why they cannot be read."""

from pathlib import Path

from membench.conversation import Conversation
from membench.load_corpus import load_corpus
from membench.load_questions import load_questions
from membench.question import Question
from membench.validate_answer_labels import validate_answer_labels


def load_inputs_or_error(
    corpus: Path, questions: Path
) -> tuple[list[Conversation], list[Question], str | None]:
    """Return the parsed inputs, or an error message instead.

    Args:
        corpus: The corpus JSONL file.
        questions: The question JSONL file.

    Returns:
        The conversations, the questions (both empty on failure) and either
        None, or a message explaining why the inputs were rejected.
    """
    try:
        conversations = load_corpus(corpus)
        labelled = load_questions(questions)
        validate_answer_labels(labelled, conversations)
    except KeyError as error:
        return [], [], f"rejected input: a record lacks the field {error}"
    except (OSError, TypeError, ValueError) as error:
        return [], [], f"rejected input: {error}"
    return conversations, labelled, None
