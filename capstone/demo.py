"""Command-line chat with the Desert Bloom presales assistant.

  python demo.py                  interactive chat (empty line to quit)
  python demo.py --script FILE    replay one buyer message per line ('#' lines skipped)

Bookings go to a temporary file unless --persist is given, so demos never take
real slots. Every turn and every guardrail event is logged to logs/assistant.log
(buyer messages are logged with phone numbers and emails masked).
"""

import argparse
import asyncio
import logging
import os
import sys
import tempfile
from pathlib import Path

import guardrails
from assistant import run_agent

BASE_DIR = Path(__file__).parent
LOG_PATH = BASE_DIR / "logs" / "assistant.log"


def setup_logging() -> logging.Logger:
    LOG_PATH.parent.mkdir(exist_ok=True)
    handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logging.getLogger("assistant").addHandler(handler)
    logging.getLogger("assistant").setLevel(logging.INFO)
    return logging.getLogger("assistant.demo")


def show(result: dict) -> None:
    print(f"\nAssistant: {result['answer']}")
    tools = ", ".join(t["name"] for t in result["tools_called"]) or "none"
    sources = ", ".join(result["sources"]) or "none"
    print(f"  [tools: {tools} | sources: {sources}]")


async def chat(messages: list[str] | None) -> None:
    log = setup_logging()
    history: list[dict] = []
    turn = 0
    print("Desert Bloom Properties presales assistant (all data is invented).")
    if messages is None:
        print("Ask about projects, payment plans, units or site visits. Empty line to quit.")

    queue = iter(messages) if messages is not None else None
    while True:
        if queue is None:
            question = input("\nYou: ").strip()
        else:
            question = next(queue, "")
            if question:
                print(f"\nYou: {question}")
        if not question:
            break
        turn += 1
        result = await run_agent(question, history)
        masked, _ = guardrails.redact(question)
        log.info(
            "turn=%d question=%r tools=%s sources=%s",
            turn, masked, [t["name"] for t in result["tools_called"]], result["sources"],
        )
        show(result)
        history += [
            {"role": "user", "content": question},
            {"role": "assistant", "content": result["answer"]},
        ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--script", type=Path, help="file with one buyer message per line")
    parser.add_argument("--persist", action="store_true", help="write bookings to data/bookings.json")
    args = parser.parse_args()

    if not args.persist:
        os.environ["BOOKINGS_PATH"] = str(Path(tempfile.mkdtemp()) / "bookings.json")
    messages = None
    if args.script:
        lines = args.script.read_text(encoding="utf-8").splitlines()
        messages = [ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")]

    sys.stdout.reconfigure(encoding="utf-8")
    try:
        asyncio.run(chat(messages))
    except (KeyboardInterrupt, EOFError):
        print()


if __name__ == "__main__":
    main()
