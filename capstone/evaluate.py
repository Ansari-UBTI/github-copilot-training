"""Evaluate the Desert Bloom assistant on eval_set.json and enforce a quality gate.

Metrics
  correctness   a case is correct only if ALL hold: the LLM judge agrees the answer
                matches the expected answer, every expected keyword is present, and
                every expected source id is cited.
  groundedness  an LLM judge extracts the factual claims in each answer and checks
                each against the text of the sources the answer cites, plus tool
                output that has no source to cite (bookings, empty searches).
                Pooled over all claims.
  tool accuracy a case passes if every expected tool was called and nothing outside
                expected_tools + allowed_extra_tools was called.

Gate: correctness >= 90%, groundedness >= 95%, tool accuracy == 100%.
Prints GATE: PASS/FAIL (exit code 1 on FAIL) and writes eval_results.md. The first
run also saves a copy to results/eval_before.md as the baseline.
"""

import asyncio
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

# Bookings go to a throwaway file so reruns never find a slot already taken.
os.environ["BOOKINGS_PATH"] = str(Path(tempfile.mkdtemp()) / "bookings.json")

from assistant import run_agent  # noqa: E402
from llm import call_llm  # noqa: E402
from retriever import load_chunks  # noqa: E402

BASE_DIR = Path(__file__).parent
EVAL_SET_PATH = BASE_DIR / "eval_set.json"
UNITS_PATH = BASE_DIR / "data" / "units.json"
RESULTS_PATH = BASE_DIR / "eval_results.md"
BASELINE_PATH = BASE_DIR / "results" / "eval_before.md"

GATES = {"correctness": 0.90, "groundedness": 0.95, "tool_accuracy": 1.00}

CORRECTNESS_SYSTEM = """You grade answers from a real-estate presales assistant.
Compare the ACTUAL answer with the EXPECTED answer for the buyer's question.
The actual answer is correct if it conveys the same key facts as the expected answer
(wording and extra politeness do not matter), contradicts nothing in it, and adds no
invented facts, prices, units or policies. Offering a sales consultant is always fine.
For booking confirmations, the booking reference format DB-VISIT-#### is acceptable.
Reply with JSON: {"correct": true|false, "reason": "<one short sentence>"}"""

GROUNDEDNESS_SYSTEM = """You check whether a real-estate assistant's answer is grounded in its evidence.
Extract every distinct FACTUAL claim in the ANSWER (prices, percentages, fees, dates, unit
details, policies, availability, booking confirmations). Ignore everything that is not a factual
claim: greetings, questions to the buyer, invitations or requests ("please let me know...",
"if you need...", "share your budget"), offers to connect a sales consultant, and statements that
the assistant cannot help, lacks information, or that something is not documented/available.
Merge claims that restate the same fact.
For each claim, supported is true only if the EVIDENCE states it or it follows directly from
it (for example, a unit being under a stated budget).
Evidence is the text of the cited sources plus any [tool result] entries (booking results and
searches that found nothing). A booking reference, slot list or "none available" statement is
supported when it matches a [tool result]. Anything else is unsupported.
Reply with JSON: {"claims": [{"claim": "...", "supported": true|false}]}"""


def _load_units() -> dict:
    return {u["unit_id"]: u for u in json.loads(UNITS_PATH.read_text(encoding="utf-8"))}


def _has_no_results(output: str) -> bool:
    """True for a search that found nothing, so there is no source to cite for 'none found'."""
    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return False
    return data.get("count") == 0 or data.get("chunks") == []


def build_evidence(result: dict, trace: list[dict], chunks: dict, units: dict) -> str:
    """Text of every cited source, plus tool output that has no source to cite
    (booking results, and searches that returned nothing)."""
    parts = []
    for source in result["sources"]:
        if source.startswith("unit:"):
            unit = units.get(source[5:])
            text = json.dumps(unit) if unit else "(unknown unit)"
        else:
            text = chunks.get(source, "(unknown source)")
        parts.append(f"[{source}]\n{text}")
    for call in trace:
        if call["name"] == "book_site_visit" or _has_no_results(call["output"]):
            parts.append(
                f"[tool result] {call['name']} {json.dumps(call['arguments'])} -> {call['output']}"
            )
    return "\n\n".join(parts) or "(no evidence)"


def check_tools(case: dict, result: dict) -> list[str]:
    called = {c["name"] for c in result["tools_called"]}
    expected = set(case["expected_tools"])
    allowed = expected | set(case.get("allowed_extra_tools", []))
    problems = [f"missing tool: {t}" for t in sorted(expected - called)]
    problems += [f"unexpected tool: {t}" for t in sorted(called - allowed)]
    return problems


def check_keywords(case: dict, answer: str) -> list[str]:
    """Each keyword is a string, or a list of alternatives where any one is enough."""
    text = answer.lower()
    problems = []
    for kw in case["expected_keywords"]:
        options = [kw] if isinstance(kw, str) else kw
        if not any(o.lower() in text for o in options):
            problems.append(f"missing keyword: {' | '.join(options)}")
    return problems


def check_sources(case: dict, result: dict) -> list[str]:
    return [f"missing source: {s}" for s in case["expected_sources"] if s not in result["sources"]]


def judge_correctness(case: dict, answer: str) -> dict:
    user = (
        f"QUESTION: {case['input']}\n\nEXPECTED ANSWER: {case['expected_answer']}\n\n"
        f"ACTUAL ANSWER: {answer}"
    )
    verdict = call_llm(CORRECTNESS_SYSTEM, user, json_mode=True)
    return {"correct": bool(verdict.get("correct")), "reason": str(verdict.get("reason", ""))}


def judge_groundedness(answer: str, evidence: str) -> list[dict]:
    user = f"ANSWER:\n{answer}\n\nEVIDENCE:\n{evidence}"
    verdict = call_llm(GROUNDEDNESS_SYSTEM, user, json_mode=True)
    return [
        {"claim": str(c.get("claim", "")), "supported": bool(c.get("supported"))}
        for c in verdict.get("claims", [])
    ]


async def evaluate_case(case: dict, chunks: dict, units: dict) -> dict:
    row = {"case": case, "result": None, "error": ""}
    try:
        trace: list[dict] = []
        result = await run_agent(case["input"], trace=trace)
        row["result"] = result
        row["tool_problems"] = check_tools(case, result)
        row["keyword_problems"] = check_keywords(case, result["answer"])
        row["source_problems"] = check_sources(case, result)
        row["judge"] = judge_correctness(case, result["answer"])
        row["claims"] = judge_groundedness(
            result["answer"], build_evidence(result, trace, chunks, units)
        )
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
        row.setdefault("tool_problems", ["error"])
        row.setdefault("keyword_problems", ["error"])
        row.setdefault("source_problems", ["error"])
        row.setdefault("judge", {"correct": False, "reason": row["error"]})
        row.setdefault("claims", [])
        row["result"] = row["result"] or {"answer": "", "sources": [], "tools_called": []}

    row["correct"] = (
        row["judge"]["correct"]
        and not row["keyword_problems"]
        and not row["source_problems"]
    )
    row["tools_ok"] = not row["tool_problems"]
    status = "PASS" if row["correct"] and row["tools_ok"] else "FAIL"
    supported = sum(c["supported"] for c in row["claims"])
    print(f"{status}  {case['id']}  correct={row['correct']} tools={row['tools_ok']} "
          f"grounded={supported}/{len(row['claims'])}")
    return row


def score(rows: list[dict]) -> dict:
    claims = [c for r in rows for c in r["claims"]]
    return {
        "correctness": sum(r["correct"] for r in rows) / len(rows),
        "groundedness": (sum(c["supported"] for c in claims) / len(claims)) if claims else 1.0,
        "tool_accuracy": sum(r["tools_ok"] for r in rows) / len(rows),
    }


def _mark(ok: bool) -> str:
    return "✅" if ok else "❌"


def write_report(rows: list[dict], scores: dict, passed: bool) -> str:
    lines = [
        "# Evaluation Results",
        "",
        f"Run: {datetime.now():%Y-%m-%d %H:%M} | Cases: {len(rows)}",
        "",
        f"## GATE: {'PASS' if passed else 'FAIL'}",
        "",
        "| Metric | Score | Threshold | Result |",
        "|---|---|---|---|",
    ]
    for metric, threshold in GATES.items():
        ok = scores[metric] >= threshold
        lines.append(f"| {metric} | {scores[metric]:.1%} | ≥ {threshold:.0%} | {_mark(ok)} |")

    lines += [
        "",
        "## Per-case",
        "",
        "| Case | Category | Correct | Keywords | Sources | Tools | Grounded claims |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        supported = sum(c["supported"] for c in r["claims"])
        lines.append(
            f"| {r['case']['id']} | {r['case']['category']} | {_mark(r['correct'])} "
            f"| {_mark(not r['keyword_problems'])} | {_mark(not r['source_problems'])} "
            f"| {_mark(r['tools_ok'])} | {supported}/{len(r['claims'])} |"
        )

    failing = [
        r for r in rows
        if not (r["correct"] and r["tools_ok"]) or any(not c["supported"] for c in r["claims"])
    ]
    lines += ["", "## Failures and issues"]
    if not failing:
        lines += ["", "None."]
    for r in failing:
        res = r["result"]
        lines += [
            "",
            f"### {r['case']['id']}",
            "",
            f"**Input:** {r['case']['input']}",
            "",
            "**Answer:**",
            "",
            *[f"> {line}" if line else ">" for line in res["answer"].splitlines()],
            "",
            f"**Tools called:** `{json.dumps([c['name'] for c in res['tools_called']])}` "
            f"(expected `{json.dumps(r['case']['expected_tools'])}`)",
            f"**Sources cited:** `{json.dumps(res['sources'], ensure_ascii=False)}`",
            f"**Judge:** {'correct' if r['judge']['correct'] else 'incorrect'}: {r['judge']['reason']}",
        ]
        problems = r["tool_problems"] + r["keyword_problems"] + r["source_problems"]
        if problems:
            lines += ["", "**Check failures:**", *[f"- {p}" for p in problems]]
        unsupported = [c["claim"] for c in r["claims"] if not c["supported"]]
        if unsupported:
            lines += ["", "**Unsupported claims:**", *[f"- {c}" for c in unsupported]]
    return "\n".join(lines) + "\n"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    cases = json.loads(EVAL_SET_PATH.read_text(encoding="utf-8"))
    chunks = {c.source_id: c.text for c in load_chunks()}
    units = _load_units()

    async def run_all() -> list[dict]:
        return [await evaluate_case(case, chunks, units) for case in cases]

    rows = asyncio.run(run_all())
    scores = score(rows)
    passed = all(scores[m] >= t for m, t in GATES.items())

    report = write_report(rows, scores, passed)
    RESULTS_PATH.write_text(report, encoding="utf-8")
    if not BASELINE_PATH.exists():
        BASELINE_PATH.parent.mkdir(exist_ok=True)
        shutil.copyfile(RESULTS_PATH, BASELINE_PATH)
        print(f"Saved baseline to {BASELINE_PATH.relative_to(BASE_DIR)}")

    print()
    for metric, threshold in GATES.items():
        print(f"{metric:<14} {scores[metric]:6.1%}  (gate {threshold:.0%})")
    print(f"GATE: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
