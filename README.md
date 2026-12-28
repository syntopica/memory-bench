<p align="center"><img src="https://raw.githubusercontent.com/syntopica/memory-bench/main/docs/images/hero.png" width="100%" alt="A white robot weighs two chat messages beside a ranked list with the correct source marked"></p>

# memory-bench

**Run an agent memory benchmark to see where search ranks the right conversation in Spanish and English.**

[![Quality on main](https://github.com/syntopica/memory-bench/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/syntopica/memory-bench/actions/workflows/quality.yml)
[![MIT license](https://img.shields.io/github/license/syntopica/memory-bench)](https://github.com/syntopica/memory-bench/blob/main/LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://github.com/syntopica/memory-bench/blob/main/pyproject.toml)

You turn on a database setting in March and undo it in June. You ask your agent which setting you use now. It finds the June conversation and still says the setting is on.

The reverse can happen too. The agent can guess the right answer from the wrong source. To check the search step on its own, memory-bench compares the conversations that SQLite finds with the ones you marked as evidence. It does not generate or grade answers.

<p align="center"><img src="https://raw.githubusercontent.com/syntopica/memory-bench/main/docs/images/how-it-works.png" width="100%" alt="Ask a question, retrieve conversations and score where the right one ranks"></p>

## Install

You need Python 3.12 or newer with SQLite FTS5 support and [uv](https://github.com/astral-sh/uv). Clone this repository or download and unpack its ZIP. Open a terminal in the folder that contains `pyproject.toml`.

The command below installs `membench` in a local `.venv` and skips the development tools. You need no model, API key or chat archive.

## Try the six conversations

Run the built-in search on the [sample conversations](https://github.com/syntopica/memory-bench/blob/main/corpora/fixture/corpus.jsonl) and [six labelled questions](https://github.com/syntopica/memory-bench/blob/main/corpora/fixture/questions.jsonl). Use a new output directory for each run.

```bash
uv run --locked --no-default-groups membench run \
  --adapter baseline_fts5 \
  --corpus corpora/fixture/corpus.jsonl \
  --questions corpora/fixture/questions.jsonl \
  --out results/fixture-baseline
```

The benchmark prints this output after installation.

```text
wrote results/fixture-baseline/raw.jsonl and results/fixture-baseline/manifest.json
recall_any_at_1@k=10: 0.6667 (over 6 questions)
recall_any_at_5@k=10: 1.0000 (over 6 questions)
recall_any_at_10@k=10: 1.0000 (over 6 questions)
recall_all_at_1@k=10: 0.6667 (over 6 questions)
recall_all_at_5@k=10: 1.0000 (over 6 questions)
recall_all_at_10@k=10: 1.0000 (over 6 questions)
reciprocal_rank@k=10: 0.8056 (over 6 questions)
scored 6 of 6 answerable questions; 0 excluded as not applicable to Track R
abstention: n/a; the question set holds no unanswerable questions
```

Search put the right conversation first for **four of six questions**. To see one miss, open `results/fixture-baseline/raw.jsonl` and look for `q3`. The Spanish question asks which database setting you ended up with.

| Rank | Conversation | What it says |
| --- | --- | --- |
| 1 | `c3` | In March you turned on write-ahead logging (WAL). |
| 2 | `c1` | You chose SQLite FTS5 for search. |
| 3 | `c5` | In June you went back to the default journal mode. |

The correct source, `c5`, counts as a miss at rank one and a hit in the first five. Even a hit at rank one would tell you nothing about which setting an agent would recommend.

## What you get

- **A search baseline.** SQLite FTS5 searches the full text of each conversation. It uses no embeddings, model or fact extraction.
- **Two kinds of recall.** For questions that need several conversations, see whether search found any of them or all of them in the first 1, 5 and 10 places.
- **A record of each miss.** Inspect the ranked conversation IDs, returned text and query time for each question.
- **A separate abstention rate.** Mark questions that have no answer and see how often search returns nothing.
- **A run manifest.** Check the input hashes, software versions, settings, indexing time and storage used.

## Status and limits

This is an early prototype. Only source discovery (Track R) and one untuned SQLite baseline work. CI runs on Ubuntu with Python 3.12 and 3.13. The example also ran on macOS with Python 3.13. Windows is unverified.

The sample is a smoke test. Recall at 5 and 10 is **saturated**. There are only six conversations, and matching any word lets common words bring back unrelated text. The values of `1.0000` cannot establish perfect search or a tie. Only first place and reciprocal rank distinguish the results here.

Each sample question has one correct source, so the two recall columns agree. Every question has an answer, so there is no abstention rate to report.

No other system has been measured. Adding one requires a code change. Beating this baseline would show only that you beat untuned full-text search on the same data.

Do not use this prototype to choose a memory system. It has no scoring thresholds. The design requires a baseline pilot. The team must derive thresholds from that pilot and commit them before any scored comparison so the results cannot influence the rules. The planned checks of how easy each system is to operate, with evidence for each score, are also missing.

To check whether an answer is current, review the actual answer against the latest decision in the source text. The planned answer test (Track A) would give one fixed reader the same text budget for each system. It is not implemented.

## The result schema

Each line of `raw.jsonl` describes one question. For a scored, answerable question, reciprocal rank is 1 divided by the rank of the first correct source, or zero if none appears within the search depth `k`. Group runs by depth before averaging it. Keep the two kinds of recall separate and check the question count beside each mean.

The [field guide](https://github.com/syntopica/memory-bench/blob/main/docs/track-r.md#the-result-schema) defines every field and explains when a score is `null`. The [specification](https://github.com/syntopica/memory-bench/blob/main/docs/spec/revision-2.md) sets the rules for the `spec_revision` in `manifest.json`.

## Privacy and safety

The baseline reads the files you select and checks local Git metadata and `uv.lock`. It sends no conversations or questions over the network. uv may download Python or build tools during setup.

Keep the output directory private. `workspace/index.db` stores the conversation text. `raw.jsonl` includes the text of search results. `manifest.json` can reveal repository URLs and includes adapter options verbatim. Keep secrets out of those options.

Use a fresh directory even after a failed run. `--force` deletes the adapter workspace and both reports of the previous run, after the program has read and accepted your conversation and question files.

## Where it fits in Syntopica

memory-bench runs on its own. It recognizes the `synthesis/` prefix used by [Atrium](https://github.com/syntopica/atrium) for derived records, but it has no Atrium adapter. The project's CI uses [codeality](https://github.com/syntopica/codeality) to check the Python code.

## Documentation

| Guide | What you can check |
| --- | --- |
| [Running Track R](https://github.com/syntopica/memory-bench/blob/main/docs/track-r.md) | Input files, flags, workspace safety and how to read a run |
| [Writing an adapter](https://github.com/syntopica/memory-bench/blob/main/docs/track-r.md#writing-an-adapter) | How to connect a system in a fork and how source IDs count |
| [Revision 2](https://github.com/syntopica/memory-bench/blob/main/docs/spec/revision-2.md) | Scoring rules, disclosure requirements and the tests for each rule |
| [Design record](https://github.com/syntopica/memory-bench/blob/main/docs/superpowers/specs/2026-09-17-memory-bench-design.md) and [build plans](https://github.com/syntopica/memory-bench/tree/main/docs/superpowers/plans) | Why the tracks are separate and where the original plans differ from the code |

## Contributing

See [CONTRIBUTING.md](https://github.com/syntopica/.github/blob/main/CONTRIBUTING.md). For a scoring bug, include a small synthetic example, the expected ranking and the result you saw in an [issue](https://github.com/syntopica/memory-bench/issues). Report security problems through the [private advisory form](https://github.com/syntopica/memory-bench/security/advisories/new).

## License

[MIT](https://github.com/syntopica/memory-bench/blob/main/LICENSE)
