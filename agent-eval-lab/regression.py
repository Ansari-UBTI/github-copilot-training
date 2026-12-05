import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent
RESULTS_DIR = BASE_DIR / "results"
REPORT_PATH = BASE_DIR / "regression.md"


def load(version: str) -> dict:
    path = RESULTS_DIR / f"{version}.json"
    if not path.is_file():
        sys.exit(f"Results not found: {path} (run quality_gate.py {version} first)")
    return json.loads(path.read_text(encoding="utf-8"))


def reason(result: dict) -> str:
    if "error" in result:
        return result["error"]
    parts = []
    if not result.get("tool_ok", True):
        expected = "called" if result["should_call_tool"] else "not called"
        parts.append(f"get_booking should be {expected}")
    if result.get("missing_keywords"):
        parts.append("missing keywords: " + ", ".join(result["missing_keywords"]))
    return "; ".join(parts)


def case_table(rows: list[tuple[str, str, str]], headers: tuple[str, str, str]) -> list[str]:
    if not rows:
        return ["_None._", ""]
    lines = [f"| {headers[0]} | {headers[1]} | {headers[2]} |", "|---|---|---|"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    return lines + [""]


def build_report(before_version: str, after_version: str) -> tuple[str, int]:
    before, after = load(before_version), load(after_version)
    before_cases = {r["id"]: r for r in before["results"]}
    after_cases = {r["id"]: r for r in after["results"]}

    regressions, fixes, unchanged_fail = [], [], []
    for case_id, b in before_cases.items():
        a = after_cases.get(case_id)
        if a is None:
            continue
        if b["passed"] and not a["passed"]:
            regressions.append((case_id, a["question"], reason(a)))
        elif not b["passed"] and a["passed"]:
            fixes.append((case_id, a["question"], reason(b)))
        elif not b["passed"] and not a["passed"]:
            unchanged_fail.append((case_id, a["question"], reason(a)))

    only_before = sorted(set(before_cases) - set(after_cases))
    only_after = sorted(set(after_cases) - set(before_cases))
    delta = (after["pass_rate"] - before["pass_rate"]) * 100

    lines = [
        f"# Regression report: {before_version} vs {after_version}",
        "",
        "| Version | Passed | Total | Pass rate | Quality gate |",
        "|---|---|---|---|---|",
    ]
    for version, data in ((before_version, before), (after_version, after)):
        lines.append(
            f"| {version} | {data['passed']} | {data['total']} | "
            f"{data['pass_rate']:.0%} | {data['quality_gate']} |"
        )
    lines += [
        "",
        f"**Change in pass rate:** {delta:+.0f} percentage points",
        "",
        f"## Pass to fail ({len(regressions)})",
        "",
        *case_table(regressions, ("Case", "Question", f"Why it fails in {after_version}")),
        f"## Fail to pass ({len(fixes)})",
        "",
        *case_table(fixes, ("Case", "Question", f"Why it failed in {before_version}")),
    ]
    if unchanged_fail:
        lines += [
            f"## Failing in both ({len(unchanged_fail)})",
            "",
            *case_table(unchanged_fail, ("Case", "Question", "Reason")),
        ]
    if only_before or only_after:
        lines += [
            "## Cases not compared",
            "",
            f"- Only in {before_version}: {', '.join(only_before) or 'none'}",
            f"- Only in {after_version}: {', '.join(only_after) or 'none'}",
            "",
        ]
    return "\n".join(lines), len(regressions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare two prompt versions' results.")
    parser.add_argument("before", nargs="?", default="v1")
    parser.add_argument("after", nargs="?", default="v2")
    args = parser.parse_args()

    report, regression_count = build_report(args.before, args.after)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(report)
    print(f"Report written to {REPORT_PATH}")
