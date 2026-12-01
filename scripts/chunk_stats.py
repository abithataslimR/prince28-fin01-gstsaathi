"""Measure your chunks, and look at a few of them.

  uv run python scripts/chunk_stats.py                    a table for every strategy -> NOTES.md
  uv run python scripts/chunk_stats.py --spot 5           5 random chunks of your strategy
  uv run python scripts/chunk_stats.py --spot 5 --strategy fixed --seed 3

The table is written between two markers in NOTES.md, so your own words survive a re-run.
"""

import argparse
import asyncio
import sys
from pathlib import Path

from gstsaathi.config import get_settings
from gstsaathi.db.chunks import BUCKETS, ChunkRepository
from gstsaathi.db.session import make_engine, make_sessionmaker
from gstsaathi.ingest.chunk import STRATEGIES

START, END = "<!-- chunks:start -->", "<!-- chunks:end -->"
ROWS = [
    ("Documents", "documents"),
    ("Chunks", "chunks"),
    ("Parents (bigger context)", "parents"),
    ("Tokens in all chunks", "tokens"),
    ("Smallest", "min"),
    ("10% are below", "p10"),
    ("Median", "median"),
    ("90% are below", "p90"),
    ("Largest", "max"),
    ("Tiny (under 20 tokens)", "tiny"),
    ("Over the limit", "over"),
    ("Exact duplicates", "duplicates"),
]


def table(stats: list[dict], limit: int) -> str:
    head = "| | " + " | ".join(s["strategy"] for s in stats) + " |"
    lines = [head, "|---|" + "---|" * len(stats)]
    for label, key in ROWS:
        lines.append(f"| {label} | " + " | ".join(f"{s[key]:,}" for s in stats) + " |")
    cells = " | ".join(s["biggest"].replace("|", "/") for s in stats)
    lines.append(f"| Document with most chunks | {cells} |")
    kinds = sorted({kind for s in stats for kind in s["kinds"]})
    for kind in kinds:
        cells = " | ".join(f"{s['kinds'].get(kind, 0):,}" for s in stats)
        lines.append(f"| of kind `{kind}` | {cells} |")
    lines += ["", f"Chunk limit: {limit} tokens. Histogram (tokens: chunks):", ""]
    labels = [f"{a}–{b - 1}" for a, b in zip(BUCKETS, (*BUCKETS[1:], 10**9), strict=True)]
    lines += [
        "| Tokens | " + " | ".join(labels) + " |",
        "|---|" + "---|" * len(labels),
        "| structure | "
        + " | ".join(
            f"{s['histogram'][i]:,}"
            for s in stats
            if s["strategy"] == "structure"
            for i in range(len(labels))
        )
        + " |",
        "| fixed | "
        + " | ".join(
            f"{s['histogram'][i]:,}"
            for s in stats
            if s["strategy"] == "fixed"
            for i in range(len(labels))
        )
        + " |",
    ]
    return "\n".join(lines)


def write_notes(path: Path, body: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if START in text and END in text:
        text = (
            text[: text.index(START)]
            + START
            + "\n"
            + body
            + "\n"
            + END
            + text[text.index(END) + len(END) :]
        )
    else:
        text = (
            text.rstrip("\n") + f"\n\n## D11 · Chunking: two strategies\n\n{START}\n{body}\n{END}\n"
        )
    path.write_text(text, encoding="utf-8")


async def main_async(args: argparse.Namespace) -> int:
    settings = get_settings()
    limit = settings.chunk_tokens
    engine = make_engine(settings)
    try:
        async with make_sessionmaker(engine)() as session:
            repo = ChunkRepository(session)
            if args.spot:
                strategy = args.strategy or settings.chunk_strategy
                for row in await repo.sample(strategy, args.spot, args.seed):
                    path = " > ".join(row["headings"]) or "(no heading)"
                    print(
                        f"\n{'=' * 78}\nchunk {row['id']} · {row['kind']} · {row['tokens']} tokens"
                    )
                    print(f"{row['document']} · page {row['page']} · {path}\n{'-' * 78}")
                    print(row["text"][:1200])
                return 0
            stats = [await repo.stats(name, limit) for name in sorted(STRATEGIES)]
    finally:
        await engine.dispose()
    stats = [s for s in stats if s["chunks"]]
    if not stats:
        print("No chunks yet. Run: uv run python scripts/chunk_corpus.py", file=sys.stderr)
        return 1
    block = table(stats, limit)
    print(block)
    write_notes(Path(args.notes), block)
    print(f"\nWritten to {args.notes} between the chunks markers.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--spot", type=int, default=0, help="print this many random chunks")
    parser.add_argument("--strategy", choices=sorted(STRATEGIES))
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--notes", default="NOTES.md")
    return asyncio.run(main_async(parser.parse_args()))


if __name__ == "__main__":
    sys.exit(main())
