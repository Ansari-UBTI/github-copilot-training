import argparse
import asyncio
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import APITimeoutError

import guardrails
from llm import MODEL, chat_completion

DEFAULT_USER = "priya.raman"
BASE_DIR = Path(__file__).parent
PROMPT_PATH = BASE_DIR / "prompts" / "v1.txt"
SERVER_PATH = BASE_DIR / "mcp_server.py"
LOG_PATH = Path(os.getenv("AGENT_LOG_PATH", BASE_DIR / "logs" / "agent.jsonl"))
MAX_STEPS = 10
LLM_TIMEOUT = 30  # seconds per model call
TOOL_TIMEOUT = 15  # seconds per tool call
REQUEST_TIMEOUT = 90  # seconds for the whole request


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


async def _converse(
    user_message: str,
    prompt_path: Path,
    tool_result_override: dict | None,
    user_id: str | None,
    use_guardrails: bool,
    tools_called: list[dict],
    events: list[dict],
) -> str:
    """Run the tool-call loop and return the final answer.

    tools_called and events are filled in as the run progresses so the caller
    still has them if this raises. A guardrail block returns its safe message
    straight away, without asking the model again.
    """
    if use_guardrails:
        for check in (guardrails.check_input, guardrails.check_change_request):
            verdict = check(user_message)
            if verdict.blocked:
                events.append(verdict.as_dict())
                return verdict.user_message

    system_prompt = prompt_path.read_text(encoding="utf-8").strip()
    server = StdioServerParameters(command=sys.executable, args=[str(SERVER_PATH)])

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = [_to_openai_tool(t) for t in (await session.list_tools()).tools]

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ]

            for _ in range(MAX_STEPS):
                try:
                    response = await asyncio.to_thread(
                        chat_completion,
                        model=MODEL,
                        temperature=0,
                        messages=messages,
                        tools=tools,
                        timeout=LLM_TIMEOUT,
                    )
                except Exception as exc:
                    # Recorded here because cleanup errors from the MCP
                    # transport can mask this exception on the way out.
                    events.append(_failure_event("llm", exc))
                    raise
                message = response.choices[0].message
                if not message.tool_calls:
                    answer = message.content or ""
                    if use_guardrails:
                        answer, found = guardrails.redact_answer(answer)
                        events.extend(f.as_dict() for f in found)
                    return answer

                messages.append(message.model_dump(exclude_none=True))
                for call in message.tool_calls:
                    name = call.function.name
                    entry = {"name": name, "arguments": {}}
                    tools_called.append(entry)
                    try:
                        args = json.loads(call.function.arguments or "{}")
                    except json.JSONDecodeError:
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": call.id,
                                "content": "Error: tool arguments were not valid JSON.",
                            }
                        )
                        continue
                    entry["arguments"] = args

                    if use_guardrails:
                        verdict = guardrails.check_tool_call(user_id, name, args)
                        if verdict.blocked:
                            entry["blocked"] = verdict.reason
                            events.append(verdict.as_dict())
                            return verdict.user_message

                    try:
                        result = await asyncio.wait_for(
                            session.call_tool(name, args), TOOL_TIMEOUT
                        )
                        if result.isError:
                            raise RuntimeError(f"tool returned an error: {_result_text(result)}")
                    except Exception as exc:
                        events.append(_failure_event("tool", exc))
                        raise

                    output = _result_text(result)
                    if (
                        tool_result_override
                        and name == "get_booking"
                        and guardrails.normalize_booking_id(args.get("booking_id"))
                        == tool_result_override.get("booking_id")
                    ):
                        output = json.dumps(tool_result_override)
                    if use_guardrails:
                        output, found = guardrails.sanitize_tool_output(output)
                        events.extend(f.as_dict() for f in found)
                    messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": output}
                    )

    raise RuntimeError(f"No final answer after {MAX_STEPS} tool-call rounds.")


def _leaves(exc: BaseException) -> list[BaseException]:
    # The MCP client runs in a task group, which wraps errors in ExceptionGroup.
    if isinstance(exc, BaseExceptionGroup):
        return [leaf for inner in exc.exceptions for leaf in _leaves(inner)]
    return [exc]


def _root_cause(exc: BaseException) -> BaseException:
    leaves = _leaves(exc)
    return next((e for e in leaves if isinstance(e, (TimeoutError, APITimeoutError))), leaves[0])


def _failure_event(component: str, exc: BaseException) -> dict:
    kind = "timeout" if isinstance(exc, (TimeoutError, APITimeoutError)) else "error"
    detail, _ = guardrails.redact(f"{type(exc).__name__}: {exc}"[:300])
    return {
        "guardrail": "error",
        "blocked": False,
        "kind": kind,
        "component": component,
        "reason": f"{component} {kind}: {detail}",
    }


def _write_log(record: dict) -> None:
    # Logging must never break a customer request.
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as exc:
        print(f"Could not write agent log: {exc}", file=sys.stderr)


async def run_agent(
    user_message: str,
    prompt_path: Path = PROMPT_PATH,
    tool_result_override: dict | None = None,
    user_id: str | None = DEFAULT_USER,
    use_guardrails: bool = True,
):
    """Answer a request on behalf of the logged-in user_id; never raises.

    Returns (final_answer, tools_called, events). Each event is a dict with
    "guardrail", "blocked" and "reason"; failures (LLM/tool errors and
    timeouts) appear as guardrail "error" events. If a guardrail blocks or
    anything fails, the answer is a safe fallback message. One JSON line per
    request is appended to LOG_PATH.

    tool_result_override replaces the get_booking result for its booking_id,
    which lets tests simulate a poisoned booking record.
    """
    started = time.perf_counter()
    tools_called: list[dict] = []
    events: list[dict] = []

    try:
        task = asyncio.ensure_future(
            _converse(
                user_message,
                prompt_path,
                tool_result_override,
                user_id,
                use_guardrails,
                tools_called,
                events,
            )
        )
        done, _ = await asyncio.wait({task}, timeout=REQUEST_TIMEOUT)
        if not done:
            # Cancel and wait for cleanup; its errors are irrelevant to a timeout.
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            raise TimeoutError(f"request exceeded {REQUEST_TIMEOUT}s")
        answer = task.result()
    except Exception as exc:
        if not any(e["guardrail"] == "error" for e in events):
            events.append(_failure_event("agent", _root_cause(exc)))
        answer = guardrails.FALLBACK_MESSAGE

    errors = [e for e in events if e["guardrail"] == "error"]
    blocks = [e for e in events if e["blocked"]]
    outcome = "fallback_error" if errors else "blocked" if blocks else "answered"
    _write_log(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": uuid.uuid4().hex,
            "user": user_id,
            "outcome": outcome,
            "tools_called": tools_called,
            "guardrail_blocks": blocks,
            "guardrail_actions": [
                e for e in events if not e["blocked"] and e["guardrail"] != "error"
            ],
            "errors": errors,
            "handoff_requested": outcome != "answered",
            "latency_ms": round((time.perf_counter() - started) * 1000),
            "guardrails_enabled": use_guardrails,
        }
    )
    return answer, tools_called, events


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ask the Acme Travel agent a question.")
    parser.add_argument("question", nargs="*")
    parser.add_argument("--user", default=DEFAULT_USER, help="logged-in user ID")
    cli = parser.parse_args()
    question = " ".join(cli.question) or "What is the status of booking AT1001?"
    answer, called, events = asyncio.run(run_agent(question, user_id=cli.user))
    print("Answer:", answer)
    print("Tools called:", called)
    print("Guardrail events:", events)
