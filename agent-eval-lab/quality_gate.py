import argparse
import asyncio
import json
import sys
from pathlib import Path

from agent import BASE_DIR, run_agent

EVAL_SET_PATH = BASE_DIR / "eval_set.json"
RESULTS_DIR = BASE_DIR / "results"
TOOL_NAME = "get_booking"
PASS_THRESHOLD = 0.8


async def evaluate_case(case: dict, prompt_path: Path) -> dict:
    result = {
        "id": case["id"],
        "question": case["question"],
        "should_call_tool": case["should_call_tool"],
        "expected_keywords": case["expected_keywords"],
    }
    try:
        answer, tools_called = await run_agent(case["question"], prompt_path)
    except Exception as exc:
        return {**result, "passed": False, "error": f"{type(exc).__name__}: {exc}"}

    tool_called = any(call["name"] == TOOL_NAME for call in tools_called)
    missing = [
        kw for kw in case["expected_keywords"] if kw.lower() not in answer.lower()
    ]
    tool_ok = tool_called == case["should_call_tool"]
    return {
        **result,
        "answer": answer,
        "tools_called": tools_called,
        "tool_ok": tool_ok,
        "missing_keywords": missing,
        "passed": tool_ok and not missing,
    }


def describe_failure(result: dict) -> str:
    if "error" in result:
        return result["error"]
    reasons = []
    if not result["tool_ok"]:
        expected = "called" if result["should_call_tool"] else "not called"
        reasons.append(f"{TOOL_NAME} should be {expected}")
    if result["missing_keywords"]:
        reasons.append(f"missing keywords: {result['missing_keywords']}")
    return "; ".join(reasons)


async def main(prompt_version: str) -> int:
    prompt_path = BASE_DIR / "prompts" / f"{prompt_version}.txt"
    if not prompt_path.is_file():
        print(f"Prompt not found: {prompt_path}", file=sys.stderr)
        return 2

    cases = json.loads(EVAL_SET_PATH.read_text(encoding="utf-8"))
    results = []
    for case in cases:
        result = await evaluate_case(case, prompt_path)
        results.append(result)
        status = "PASS" if result["passed"] else "FAIL"
        detail = "" if result["passed"] else f" - {describe_failure(result)}"
        print(f"[{status}] {result['id']}{detail}")

    passed = sum(r["passed"] for r in results)
    pass_rate = passed / len(results) if results else 0.0
    gate_passed = pass_rate >= PASS_THRESHOLD

    RESULTS_DIR.mkdir(exist_ok=True)
    output_path = RESULTS_DIR / f"{prompt_version}.json"
    output_path.write_text(
        json.dumps(
            {
                "prompt_version": prompt_version,
                "total": len(results),
                "passed": passed,
                "pass_rate": pass_rate,
                "threshold": PASS_THRESHOLD,
                "quality_gate": "PASS" if gate_passed else "FAIL",
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(f"\nPass rate: {passed}/{len(results)} ({pass_rate:.0%})")
    print(f"Results saved to {output_path}")
    print(f"QUALITY GATE: {'PASS' if gate_passed else 'FAIL'}")
    return 0 if gate_passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the agent eval quality gate.")
    parser.add_argument(
        "prompt_version",
        nargs="?",
        default="v1",
        help="Prompt version to evaluate, i.e. prompts/<version>.txt (default: v1)",
    )
    args = parser.parse_args()
    sys.exit(asyncio.run(main(args.prompt_version)))
