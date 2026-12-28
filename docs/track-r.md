# Running Track R

Track R checks which conversations a search system finds. Start with the [fixture run](../README.md#try-the-six-conversations). Use the same command with different input paths and a fresh output directory to try your own labelled examples.

## Prepare the inputs

Use UTF-8 JSONL, one object per line. The loaders skip blank lines. Put the conversations and their messages in chronological order. The baseline uses file order and joins each conversation's message contents with newlines.

- In the [corpus](../corpora/fixture/corpus.jsonl), give each conversation a unique `conversation_id`, a `started_at` time and a `messages` list. Each message needs `role`, `content` and `timestamp`.
- In the [question set](../corpora/fixture/questions.jsonl), supply `question_id`, `question`, `strata` and exactly one answer key. Track R loads the optional `as_of` date but ignores it when scoring.
- Use `answer_conversation_id` for one string ID or `null`. Use `answer_conversation_ids` for a list of string IDs. An empty list or a singular `null` means the corpus cannot answer the question. Missing keys, both keys together and blank IDs are errors. Check that every ID exists in your corpus. The loader does not check this for you.
- In `strata`, choose one tag from each pair in the table. You can add `temporal-contradiction` once. The tags let you group results without changing scores.

| Dimension | Choices |
| --- | --- |
| Language | `es` or `en` |
| Source | `conversation` or `note` |
| Shared vocabulary | `overlap` or `no-overlap` |
| Age | `recent` or `old` |

## Flags

| Flag | Meaning |
| --- | --- |
| `--adapter` | Required. The only registered name is `baseline_fts5`. |
| `--corpus` | Required. Path to the conversation file. |
| `--questions` | Required. Path to the labelled questions. |
| `--out` | Required. Directory for the workspace and both result files. |
| `--k` | Maximum number of ranked source slots. Defaults to 10. Values below 1 fail before the program writes output. |
| `--adapter-options` | Path to a JSON object of constructor arguments. The baseline accepts no extra arguments. |
| `--force` | Allow replacement of the run. Deletes the old reports and the workspace, including all files inside it. |

Without `--force`, the command refuses a directory that contains `manifest.json`, `raw.jsonl` or a nonempty `workspace/`. An interrupted run can leave a workspace without a manifest. Use a new directory for each run.

The program checks paths, depth, adapter name and option binding first, then parses the corpus and questions. It refuses a label that names a conversation the corpus does not hold. A forced run then removes `manifest.json`, `raw.jsonl` and `workspace/`, and creates an empty workspace before constructing the adapter. If the workspace itself is a symbolic link, the program removes the link.

## Read the results

The baseline indexes one row per conversation with SQLite FTS5 using `unicode61 remove_diacritics 2`. It quotes each word of the question and joins the terms with `OR`, including common words. It orders matches by SQLite's rank and returns at most `k` conversations. It never uses the dates to prefer a newer decision.

Read the count beside each mean. The program averages only observed values for answerable questions in a scored run. It prints `n/a` if there are none. Once the run qualifies for scoring, changing a single hit to a miss cannot remove the question from a mean. The question's labels and the requested depth determine which recall values can exist.

For example, one question needs three conversations and another needs one. Both count towards `recall_any_at_1`. Only the second counts towards `recall_all_at_1`. Treating the first as zero would penalize even a system that found all three in the first three places. On a set with many such questions, the two means can cover very different populations.

Use a corpus much larger than the depth you report. In the fixture, all six correct sources appear within the first five results. The CLI does not flag saturation. If you publish these numbers, identify recall at 5 and 10 as saturated. They cannot distinguish systems here.

## The result schema

The program writes one line of `raw.jsonl` per question in input order. Each row carries its own version so you can read it separately from the run directory. These definitions apply to version `4.0`.

| Field | How to read it |
| --- | --- |
| `schema_version` | Version of this row's format. Check it before combining runs. |
| `question_id` | ID from the question file. Use it to look up the wording and expected sources. |
| `strata` | Tags from the question, for descriptive breakdowns only. |
| `ranked_sources` | Source IDs in rank order, up to `depth`. A `null` slot means the hit named no source. |
| `applicability` | One verdict for the whole run, either `scored` or `not_applicable`. |
| `answerable` | Whether the question has at least one labelled source. |
| `answer_label_count` | Number of distinct labelled sources. Zero means unanswerable. Six copies of the same ID count once. |
| `depth` | The requested `k`, even when fewer results came back. |
| `truncated` | The harness discarded source slots beyond `k`. This flag cannot tell you whether an adapter shortened its own results to fit a text budget. |
| `recall_any_at_1`, `recall_any_at_5`, `recall_any_at_10` | A hit means at least one labelled source appeared in the first 1, 5 or 10 slots, respectively. |
| `recall_all_at_1`, `recall_all_at_5`, `recall_all_at_10` | A hit means every distinct labelled source appeared within that many slots. |
| `reciprocal_rank` | One divided by the best rank of any labelled source within `depth`. Zero if none appeared. |
| `abstained` | For an unanswerable question, `true` if the system returned nothing and `false` if it returned anything. Always `null` for an answerable question. |
| `seconds` | Elapsed time for the single query, in seconds. |
| `evidence_texts` | Text of every hit the adapter returned, including hits beyond the scoring cutoff. |

Do not pair `evidence_texts` with `ranked_sources` by position. One hit can cite three conversations and spend three slots. A hit can also keep its text here after the harness cuts its source from the ranking.

### Hits, misses and missing scores

An observed recall is `1.0` for a hit and `0.0` for a miss. Keep `any` and `all` separate. Finding one of three required conversations can give you a starting point while leaving two pieces of evidence missing. [LongMemEval](https://github.com/xiaowu0162/LongMemEval) uses a list of evidence sessions, `answer_session_ids`, for questions that can require reasoning across sessions. With one labelled source, both recalls give the same result. Adding support for several labels left the fixture scores unchanged.

Check four things before interpreting a `null`. Never average it as zero.

1. If `applicability` is `not_applicable`, all seven scores are `null` throughout the run.
2. If `answerable` is `false`, all seven scores are `null` for that question.
3. If `depth` is less than the cutoff in a recall field's name, the run never measured that recall.
4. If `answer_label_count` exceeds the cutoff, the slots cannot hold all the labels. Only the `recall_all_*` value at that cutoff is undefined for this reason.

The program checks source IDs across every response before cutting any ranking. Evidence with no source anywhere makes the whole run `not_applicable`. A single citation anywhere, even beyond `k`, makes the whole run `scored`. Then a response with only unsourced evidence earns a miss on an answerable question. A system that returns nothing throughout the run also earns misses wherever recall is measurable.

**Group reciprocal ranks by depth before averaging.** The CLI shows `reciprocal_rank@k=<k>`, while the row stores the depth separately. A first correct source at rank 11 scores zero at depth 10 and about 0.0909 at depth 20. The six recall fields already name their cutoffs. The rank of the last required source would measure how far you must read to collect all the evidence. That would need a separate field.

### Questions the corpus cannot answer

The abstention rate counts only questions with no labelled answer. Unsourced evidence still counts as a response. The CLI reports this rate separately, even if the run has no sources. It prints `n/a` when there were no unanswerable questions.

For example, a format check with 12 unanswerable rows and the same unmatched word on each row printed these lines. There was no retrieval score to compare.

```text
reciprocal_rank@k=10: n/a (over 0 questions)
scored 0 of 0 answerable questions; 0 excluded as not applicable to Track R
abstention: 1.0000 over 12 unanswerable questions
```

A system that always returns nothing can earn zero on every observed recall and 1.0000 on abstention. One that returns unsourced text for every answerable question and stays silent on the rest can show seven unavailable means and the same 1.0000. The CLI warns you when the run lacks sources. A high abstention rate alone tells you nothing about retrieval.

Never combine the populations. Counting silence on an unanswerable question as a hit would reward a system that never finds anything. Counting it as a miss would punish a correct refusal.

## Check the manifest

`manifest.json` records the [specification revision](spec/revision-2.md), adapter name and options, input paths and hashes, Git metadata when available, environment, start time, depth and ingestion cost. The version fields distinguish the manifest, raw rows and adapter contract. You can recalculate the summary from the raw rows even if you cannot reproduce the original environment.

The baseline's `ingest.persisted_bytes` covers the whole SQLite file, including its copy of the message text. Ingestion uses zero model tokens. The lock hash describes the file on disk at run time. It cannot prove which packages an environment used. Without Git history, the harness commit can be `unknown` and input commits can be `null`.

Review all files before sharing. The program removes user information from the authority of a Git URL, but paths and query strings can still contain private data. It copies options into the manifest without redaction. A custom adapter can have its own storage or network behavior. Review it before giving it data.

## Writing an adapter

Read the docstrings in [MemoryAdapter](../membench/memory_adapter.py), including the construction rules under `ADAPTER_CONTRACT_VERSION`. They define the contract. There is no plugin registration mechanism. Add an entry to [ADAPTERS](../membench/build_adapter.py) in a fork or patch. The design leaves registration open until there are two real adapters to learn from.

1. Accept a workspace `Path` first and the JSON options as keyword arguments. The CLI checks `inspect.signature(...).bind(workspace, **options)` before writing. It refuses unknown arguments instead of recording a setting the adapter ignored.
2. Use `setup()` to prepare an empty system. Write only inside `<out>/workspace/`. The adapter owns that directory. The harness writes reports in its parent and does not enforce isolation.
3. In `ingest(corpus)`, load conversations in chronological order and return an `IngestReport`.
4. In `query(question, k, token_budget)`, return a list of `Evidence` hits, best first. Cite the conversations that support each hit in order of relevance.
5. Release resources in `teardown()`. After construction the harness calls it once even if setup, ingestion or a query fails. Handle partial setup. If teardown also fails, the harness reports it on standard error and keeps the original exception. On an otherwise successful run a teardown error fails the run.

For each ID in `source_ids`, the harness strips exactly one leading `synthesis/`. It preserves case, whitespace and every other prefix. Use the corpus `conversation_id` exactly so it matches the label.

Each distinct source takes one slot at its first appearance across the ranking. Each hit without a source also takes one slot. A single memory citing five distinct conversations can use five slots and push a better source beyond `k`. The harness discards excess slots before scoring.

### The token budget

Track R passes `None` for an unlimited text budget. The planned Track A would give each system the same budget and ask one fixed reader to answer from the returned evidence. It will need a separate way to distinguish a budget cut from a depth cut.

For a finite budget, return the longest prefix that fits. Drop hits from the end without reordering or skipping an expensive hit. [count_tokens](../membench/count_tokens.py) counts each run of characters between whitespace as one token. This keeps the charge for identical text independent of model tokenizer versions.

The rule works the same way for Spanish and English. Punctuation on its own costs a token. An entire Chinese or Japanese sentence without spaces can also cost one token. Do not apply this budget to unsegmented writing. It needs a different counting rule.

## Reading the original plans

The [design record](superpowers/specs/2026-09-17-memory-bench-design.md) and [first build plan](superpowers/plans/2026-09-17-harness-core-and-baseline.md) preserve the reasoning for review. Their opening notes flag differences from the code. Use the revision in the manifest to interpret a run.

| Old name | Current meaning |
| --- | --- |
| `index_bytes` | `ingest.persisted_bytes` includes the corpus copy as well as the index. |
| `recall_at_1` | Both `recall_any_at_1` and `recall_all_at_1` give the old value on a single-label question. The same split applies at 5 and 10. Never average the pair. |
| `answer_conversation_id` | The question object uses `answer_conversation_ids`. Input files still accept either spelling, one per record. |
