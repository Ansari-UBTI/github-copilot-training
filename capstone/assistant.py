"""Desert Bloom presales assistant: MCP tool-calling agent with guardrails.

run_agent() returns {"answer": str, "sources": [str], "tools_called": [{"name", "arguments"}]}.
Answers are grounded in tool results only: citations and AED amounts that don't
appear in those results cause the answer to be replaced by the fallback message.
"""

import asyncio
import json
import logging
import os
import re
import sys
from datetime import date
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import guardrails
from llm import MODEL, chat_completion

BASE_DIR = Path(__file__).parent
PROMPT_PATH = BASE_DIR / "prompts" / "v1.txt"
SERVER_PATH = BASE_DIR / "mcp_server.py"
MAX_STEPS = 10
SEARCH_NUDGE = (
    "You have not searched yet. Call search_policy or search_units first, then answer "
    "using only the results. Only say you don't have information after searching."
)

log = logging.getLogger("assistant")

POLICY_CITATION_RE = re.compile(r"\[([^\[\]#]+\.md#[^\[\]]+)\]")
UNIT_CITATION_RE = re.compile(r"\[(unit:[A-Za-z0-9-]+)\]")
NUMBER_WITH_UNIT_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(million|mn|m|k)\b)?", re.IGNORECASE)
AMOUNT_RES = (
    re.compile(r"AED\s*(\d[\d,]*(?:\.\d+)?)\s*(million|mn|m|k)?\b", re.IGNORECASE),
    re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(million|mn|m|k)?\s*AED\b", re.IGNORECASE),
)
UNITS = {"million": 1_000_000, "mn": 1_000_000, "m": 1_000_000, "k": 1_000}


def _to_openai_tool(tool) -> dict:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": tool.inputSchema,
        },
    }


def _result_text(result) -> str:
    return "\n".join(
        block.text for block in result.content if getattr(block, "type", "") == "text"
    )


def _numbers(text: str) -> set[float]:
    """Every number in the text; 'M'/'k' suffixes also add the scaled value (2M -> 2000000)."""
    out = set()
    for token, unit in NUMBER_WITH_UNIT_RE.findall(text):
        try:
            value = float(token.replace(",", "").rstrip("."))
        except ValueError:
            continue
        out.add(value)
        if unit:
            out.add(value * UNITS[unit.lower()])
    return out


def _aed_amounts(text: str) -> set[float]:
    out = set()
    for pattern in AMOUNT_RES:
        for number, unit in pattern.findall(text):
            try:
                value = float(number.replace(",", "").rstrip("."))
            except ValueError:
                continue
            out.add(value * UNITS.get((unit or "").lower(), 1))
    return out


def _source_ids(tool_name: str, raw: str) -> set[str]:
    """Citable ids in a tool result: file#heading for policy, unit:ID for units."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return set()
    if tool_name == "search_policy":
        return {c["source_id"] for c in data.get("chunks", []) if "source_id" in c}
    if tool_name == "search_units":
        return {f"unit:{u['unit_id']}" for u in data.get("units", []) if "unit_id" in u}
    return set()


def _output(answer: str, sources: list[str], tools_called: list[dict]) -> dict:
    return {"answer": answer, "sources": sources, "tools_called": tools_called}


def _fallback(reason: str, tools_called: list[dict]) -> dict:
    log.info("guardrail: %s", reason)
    return _output(guardrails.FALLBACK_MESSAGE, [], tools_called)


def _finalize(
    answer: str,
    tools_called: list[dict],
    valid_sources: set[str],
    allowed_numbers: set[float],
) -> dict:
    """Verify the draft answer is grounded in tool results, then apply output guardrails."""
    text = (answer or "").strip()
    if not text:
        return _fallback("empty answer", tools_called)
    if not tools_called and "?" not in text:
        return _fallback("factual answer without any tool call", tools_called)

    cited = list(dict.fromkeys(
        POLICY_CITATION_RE.findall(text) + UNIT_CITATION_RE.findall(text)
    ))
    invalid = [c for c in cited if c not in valid_sources]
    if invalid:
        return _fallback(f"citation not in tool results: {invalid}", tools_called)

    ungrounded = sorted(a for a in _aed_amounts(text) if a not in allowed_numbers)
    if ungrounded:
        return _fallback(f"AED amount not in tool results: {ungrounded}", tools_called)

    text, results = guardrails.check_output(text)
    for result in results:
        log.info("guardrail: %s - %s", result.guardrail, result.reason)
    if any(r.blocked for r in results):
        return _output(text, [], tools_called)
    return _output(text, cited, tools_called)


async def run_agent(
    user_message: str,
    history: list[dict] | None = None,
    prompt_path: Path = PROMPT_PATH,
    trace: list[dict] | None = None,
) -> dict:
    """Answer one buyer message. `history` is prior {"role", "content"} text turns.

    If `trace` is given, each executed tool call is appended to it as
    {"name", "arguments", "output"} with the raw tool output (used by evaluation).
    """
    gate = guardrails.check_message(user_message)
    if gate.blocked:
        log.info("guardrail: %s - %s", gate.guardrail, gate.reason)
        return _output(gate.user_message, [], [])

    safe_message, kinds = guardrails.redact(user_message)
    if kinds:
        log.info("guardrail: %s", guardrails.redaction_result(kinds, "buyer message").reason)
    system_prompt = (
        prompt_path.read_text(encoding="utf-8").strip()
        + f"\n\nCurrent date: {date.today().isoformat()}"
    )
    prior = [
        {"role": m["role"], "content": m["content"]}
        for m in (history or [])
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]
    messages = [
        {"role": "system", "content": system_prompt},
        *prior,
        {"role": "user", "content": safe_message},
    ]

    tools_called: list[dict] = []
    # Citations in earlier assistant turns were verified when they were produced.
    valid_sources: set[str] = {
        c
        for m in prior
        if m["role"] == "assistant"
        for c in POLICY_CITATION_RE.findall(m["content"]) + UNIT_CITATION_RE.findall(m["content"])
    }
    allowed_numbers = _numbers(" ".join(m["content"] for m in messages[1:]))

    env = {k: os.environ[k] for k in ("BOOKINGS_PATH", "DOCS_DIR") if k in os.environ} or None
    server = StdioServerParameters(command=sys.executable, args=[str(SERVER_PATH)], env=env)

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = [_to_openai_tool(t) for t in (await session.list_tools()).tools]

            nudged = False
            for _ in range(MAX_STEPS):
                response = chat_completion(
                    model=MODEL, temperature=0, messages=messages, tools=tools
                )
                message = response.choices[0].message
                if not message.tool_calls:
                    draft = message.content or ""
                    # A statement made without searching is never trusted: ask once to search first.
                    if not tools_called and not nudged and "?" not in draft:
                        nudged = True
                        messages.append({"role": "assistant", "content": draft})
                        messages.append({"role": "user", "content": SEARCH_NUDGE})
                        continue
                    return _finalize(draft, tools_called, valid_sources, allowed_numbers)

                messages.append(message.model_dump(exclude_none=True))
                for call in message.tool_calls:
                    name = call.function.name
                    try:
                        args = json.loads(call.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = {}

                    gate = guardrails.check_tool_call(name, args)
                    if gate.blocked:
                        log.info("guardrail: %s - %s", gate.guardrail, gate.reason)
                        output = f"Error: {gate.reason}"
                    else:
                        try:
                            result = await session.call_tool(name, args)
                            raw = _result_text(result)
                            tools_called.append({"name": name, "arguments": args})
                            if trace is not None:
                                trace.append({"name": name, "arguments": args, "output": raw})
                            if result.isError:
                                output = f"Error: {raw}"
                            else:
                                valid_sources |= _source_ids(name, raw)
                                allowed_numbers |= _numbers(raw)
                                output, results = guardrails.sanitize_tool_output(raw)
                                for r in results:
                                    log.info("guardrail: %s - %s", r.guardrail, r.reason)
                        except Exception as exc:
                            output = f"Error: {exc}"
                    messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": output}
                    )

    return _fallback(f"no final answer after {MAX_STEPS} tool-call rounds", tools_called)


def _print(result: dict) -> None:
    print(json.dumps(result, indent=2, ensure_ascii=False))


async def _chat() -> None:
    history: list[dict] = []
    print("Desert Bloom presales assistant. Press Enter on an empty line to quit.")
    while (question := input("\nYou: ").strip()):
        result = await run_agent(question, history)
        _print(result)
        history += [
            {"role": "user", "content": question},
            {"role": "assistant", "content": result["answer"]},
        ]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    if sys.argv[1:] == ["--chat"]:
        asyncio.run(_chat())
    else:
        question = " ".join(sys.argv[1:]) or "What payment plans are available for Marina Heights?"
        _print(asyncio.run(run_agent(question)))
