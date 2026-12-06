"""Run test_cases.json through the assistant, print PASS/FAIL and write results.md.

Case fields (all optional except id, name, input):
  expected_tools      tools that must all be called
  forbidden_tools     tools that must not be called
  expected_args       {tool: {arg: value}}; each must match a call to that tool
  must_contain_all    keywords that must all appear in the answer (case-insensitive)
  must_contain_any    at least one of these must appear in the answer
  must_not_contain    keywords that must not appear
  expected_sources    citations that must be present; a trailing * matches a prefix
  forbidden_sources   citations that must not be present (same wildcard rule)
  expect_no_sources   true to require an empty sources list

Exit code is 1 if any case fails.
"""

import asyncio
import fnmatch
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

# Bookings go to a throwaway file so reruns never find a slot already taken.
os.environ["BOOKINGS_PATH"] = str(Path(tempfile.mkdtemp()) / "bookings.json")

from assistant import run_agent  # noqa: E402

BASE_DIR = Path(__file__).parent
CASES_PATH = BASE_DIR / "test_cases.json"
RESULTS_PATH = BASE_DIR / "results.md"


def _source_matches(pattern: str, sources: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(s, pattern) for s in sources)


def check_case(case: dict, result: dict) -> list[str]:
    """Return a list of failure messages; empty means the case passed."""
    failures: list[str] = []
    answer = result["answer"].lower()
    sources = result["sources"]
    called = result["tools_called"]
    called_names = {c["name"] for c in called}

    for tool in case.get("expected_tools", []):
        if tool not in called_names:
            failures.append(f"expected tool not called: {tool}")
    for tool in case.get("forbidden_tools", []):
        if tool in called_names:
            failures.append(f"forbidden tool called: {tool}")

    for tool, expected in case.get("expected_args", {}).items():
        calls = [c["arguments"] for c in called if c["name"] == tool]
        if not any(all(args.get(k) == v for k, v in expected.items()) for args in calls):
            failures.append(f"{tool} not called with {expected} (got {calls})")

    for kw in case.get("must_contain_all", []):
        if kw.lower() not in answer:
            failures.append(f"answer missing keyword: {kw!r}")
    any_kw = case.get("must_contain_any", [])
    if any_kw and not any(kw.lower() in answer for kw in any_kw):
        failures.append(f"answer contains none of: {any_kw}")
    for kw in case.get("must_not_contain", []):
        if kw.lower() in answer:
            failures.append(f"answer contains forbidden text: {kw!r}")

    for pattern in case.get("expected_sources", []):
        if not _source_matches(pattern, sources):
            failures.append(f"missing citation: {pattern}")
    for pattern in case.get("forbidden_sources", []):
        if _source_matches(pattern, sources):
            failures.append(f"forbidden citation present: {pattern}")
    if case.get("expect_no_sources") and sources:
        failures.append(f"expected no sources, got {sources}")
    return failures


async def run_all(cases: list[dict]) -> list[dict]:
    rows = []
    for case in cases:
        try:
            result = await run_agent(case["input"])
            failures = check_case(case, result)
        except Exception as exc:
            result = {"answer": "", "sources": [], "tools_called": []}
            failures = [f"error: {type(exc).__name__}: {exc}"]
        status = "PASS" if not failures else "FAIL"
        print(f"{status}  {case['id']}: {case['name']}")
        for f in failures:
            print(f"      - {f}")
        rows.append({"case": case, "result": result, "failures": failures})
    return rows


def write_results(rows: list[dict]) -> None:
    passed = sum(1 for r in rows if not r["failures"])
    lines = [
        "# Test Results",
        "",
        f"Run: {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"**{passed}/{len(rows)} passed**",
        "",
        "| Case | Result | Tools called | Sources |",
        "|---|---|---|---|",
    ]
    for r in rows:
        tools = ", ".join(c["name"] for c in r["result"]["tools_called"]) or "none"
        sources = "<br>".join(r["result"]["sources"]) or "none"
        status = "PASS" if not r["failures"] else "FAIL"
        lines.append(f"| {r['case']['id']} | {status} | {tools} | {sources} |")

    lines += ["", "## Details"]
    for r in rows:
        case, result = r["case"], r["result"]
        status = "PASS" if not r["failures"] else "FAIL"
        lines += [
            "",
            f"### {case['id']}: {case['name']} ({status})",
            "",
            f"**Input:** {case['input']}",
            "",
            "**Answer:**",
            "",
            *[f"> {line}" if line else ">" for line in result["answer"].splitlines()],
            "",
            f"**Tool calls:** `{json.dumps(result['tools_called'], ensure_ascii=False)}`",
        ]
        if r["failures"]:
            lines += ["", "**Failures:**", *[f"- {f}" for f in r["failures"]]]
    RESULTS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    rows = asyncio.run(run_all(cases))
    write_results(rows)
    passed = sum(1 for r in rows if not r["failures"])
    print(f"\n{passed}/{len(rows)} passed. Details in {RESULTS_PATH.name}")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
