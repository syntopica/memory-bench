"""Command line for running a memory system against a labelled question set."""

import argparse
import inspect
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from membench.adapter_lifecycle import adapter_lifecycle
from membench.build_adapter import ADAPTERS, build_adapter
from membench.build_manifest import build_manifest
from membench.clear_workspace import clear_workspace
from membench.load_inputs_or_error import load_inputs_or_error
from membench.load_options_or_error import load_options_or_error
from membench.print_run_summary import print_run_summary
from membench.run_track_r import run_track_r
from membench.validate_run_paths import validate_run_paths
from membench.write_run import write_run


def main(argv: Sequence[str] | None = None) -> int:
    """Run one system over one corpus and write the run's artifacts.

    Every failure below exits 2 before creating or touching the output
    directory, so a rejected run cannot leave behind an artifact that
    misrepresents what happened.

    Args:
        argv: Command-line arguments, or None to read `sys.argv`.

    Returns:
        0 on success, 2 when the request cannot produce a run that describes
        itself correctly.
    """
    parser = argparse.ArgumentParser(prog="membench")
    subcommands = parser.add_subparsers(dest="command", required=True)
    run = subcommands.add_parser("run", help="Score one system's source discovery")
    run.add_argument("--adapter", required=True)
    run.add_argument("--corpus", type=Path, required=True)
    run.add_argument("--questions", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--k", type=int, default=10)
    run.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing run directory and clear its adapter workspace",
    )
    run.add_argument(
        "--adapter-options", type=Path, default=None, help="JSON object of options for the adapter"
    )
    args = parser.parse_args(argv)

    options, options_error = load_options_or_error(args.adapter_options)
    if options_error is not None:
        print(options_error, file=sys.stderr)
        return 2

    paths_error = validate_run_paths(args)
    if paths_error is not None:
        print(paths_error, file=sys.stderr)
        return 2

    if args.adapter not in ADAPTERS:
        print(
            f"unknown adapter: {args.adapter}; known: {', '.join(sorted(ADAPTERS))}",
            file=sys.stderr,
        )
        return 2

    workspace = args.out / "workspace"
    try:
        inspect.signature(ADAPTERS[args.adapter]).bind(workspace, **options)
    except TypeError as error:
        print(f"rejected adapter option: {error}", file=sys.stderr)
        return 2

    conversations, questions, inputs_error = load_inputs_or_error(args.corpus, args.questions)
    if inputs_error is not None:
        print(inputs_error, file=sys.stderr)
        return 2

    # Cleared only after every refusal above, so a rejected forced run leaves
    # the previous run as it was. Without --force a previous run was already
    # refused. The old reports go too: a run that fails from here on must not
    # leave them describing a workspace they did not come from.
    if args.force:
        clear_workspace(workspace)
        for report in ("manifest.json", "raw.jsonl"):
            (args.out / report).unlink(missing_ok=True)
    workspace.mkdir(parents=True, exist_ok=True)
    adapter = build_adapter(args.adapter, workspace, options)
    started_at = datetime.now(UTC)
    with adapter_lifecycle(adapter):
        adapter.setup()
        ingest = adapter.ingest(conversations)
        results = run_track_r(adapter, questions, args.k)

    manifest = build_manifest(
        run_id=args.out.name,
        adapter_name=args.adapter,
        corpus_path=args.corpus,
        questions_path=args.questions,
        k=args.k,
        adapter_options=options,
        started_at=started_at,
    )
    write_run(args.out, manifest, results, ingest)
    print(f"wrote {args.out}/raw.jsonl and {args.out}/manifest.json")

    print_run_summary(results, args.k)
    return 0
