"""CLI.

  python ask.py "What was UK CAC in September 2026?"
  python ask.py --all          # runs questions.txt, writes answers.md
"""
import asyncio
import sys
from datetime import date
from pathlib import Path

from fizzwell.agent import MODEL, answer

ROOT = Path(__file__).resolve().parent


async def run_all() -> None:
    questions = [q.strip() for q in (ROOT / "questions.txt").read_text().splitlines() if q.strip()]
    parts = [f"# Fizzwell assistant: answers\n\nGenerated {date.today()} by `python ask.py --all` "
             f"with {MODEL}. Output is unedited.\n"]
    for i, q in enumerate(questions, 1):
        print(f"[{i}/{len(questions)}] {q}", file=sys.stderr)
        parts.append(f"## {i}. {q}\n\n{await answer(q)}\n")
        (ROOT / "answers.md").write_text("\n".join(parts))  # save as we go
    print("wrote answers.md", file=sys.stderr)


def _leaf_errors(e: BaseException) -> list[BaseException]:
    subs = getattr(e, "exceptions", None)
    return [leaf for s in subs for leaf in _leaf_errors(s)] if subs else [e]


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    try:
        if sys.argv[1] == "--all":
            asyncio.run(run_all())
        else:
            print(asyncio.run(answer(" ".join(sys.argv[1:]))))
    except Exception as e:
        for err in _leaf_errors(e):  # MCP's task groups wrap errors in ExceptionGroups
            if "RateLimit" in type(err).__name__ or "429" in str(err):
                sys.exit(f"Gemini rate limit hit: {err}")
        raise


if __name__ == "__main__":
    main()
