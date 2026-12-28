"""Print what a finished run scored."""

from collections.abc import Sequence

from membench.abstention_rate import abstention_rate
from membench.metric_means import metric_means
from membench.metric_observations import metric_observations
from membench.question_result import QuestionResult


def print_run_summary(results: Sequence[QuestionResult], k: int) -> None:
    """Print each metric with its denominator, then the abstention line.

    Args:
        results: One entry per question.
        k: Ranking depth the run was scored at.
    """
    answerable = [result for result in results if result.answerable]
    # Counted among the answerable rows only. Applicability is a verdict on
    # the whole run, so this is all of them or none; counting the unanswerable
    # rows in as well would subtract them twice and report a negative tally.
    excluded = [result for result in answerable if result.applicability != "scored"]
    # Each mean carries the number of questions it was taken over, because
    # they are not all taken over the same ones: an all-recall is undefined
    # for every question carrying more distinct labels than the depth can
    # hold, so its mean can rest on a fraction of the rows the any-recall
    # beside it rests on. Undenominated in one block, they read as comparable.
    observations = metric_observations(results)
    for metric, mean in metric_means(results).items():
        value = "n/a" if mean is None else format(mean, ".4f")
        observed = observations[metric]
        noun = "question" if observed == 1 else "questions"
        print(f"{metric}@k={k}: {value} (over {observed} {noun})")
    print(
        f"scored {len(answerable) - len(excluded)} of {len(answerable)} answerable questions; "
        f"{len(excluded)} excluded as not applicable to Track R"
    )
    # The unanswerable population is printed outside the metric block on
    # purpose. It is not a retrieval number and must not be read beside the
    # means as though it could be averaged with them: a system that returns
    # nothing everywhere earns 0.0 on every line above and 1.0 on this one.
    rate = abstention_rate(results)
    unanswerable = len(results) - len(answerable)
    # Said on the line itself, not only in `abstention_rate`'s docstring,
    # because this is where the number is read. A system whose evidence never
    # names a source scores n/a on all seven metrics above and can still
    # decline every unanswerable question, leaving a perfect 1.0000 as the
    # only figure on the page. Nothing was lifted - abstention is never
    # averaged into a recall - but unqualified it reads as a result, and it is
    # not one.
    # Read off the rows rather than off `excluded`: a run of nothing but
    # unanswerable questions has no answerable row to be excluded, and that is
    # the case where the abstention rate is most alone on the page.
    caveat = (
        "; independent of the Track R verdict above - silence is observable without"
        " provenance, so this is not a Track R score"
        if any(result.applicability != "scored" for result in results)
        else ""
    )
    print(
        "abstention: n/a; the question set holds no unanswerable questions"
        if rate is None
        else f"abstention: {rate:.4f} over {unanswerable} unanswerable "
        + ("question" if unanswerable == 1 else "questions")
        + caveat
    )
