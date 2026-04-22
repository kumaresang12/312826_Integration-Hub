"""Shared fixtures and hooks for classify_intent tests."""

import importlib
import sys


def pytest_sessionfinish(session, exitstatus):
    """Print classification report table after all tests complete."""
    # Access the already-loaded test module to get the shared list
    mod = sys.modules.get("tests.test_classify_intent") or sys.modules.get(
        "test_classify_intent"
    )
    if mod is None:
        return
    rows = getattr(mod, "_REPORT_ROWS", [])
    if not rows:
        return

    col_msg = max(max(len(r["message"]) for r in rows), 7)
    col_st = max(max(len(r["state"]) for r in rows), 5)
    col_exp = max(max(len(r["expected"]) for r in rows), 8)
    col_act = max(max(len(r["actual"]) for r in rows), 6)
    col_path = max(max(len(r["path"]) for r in rows), 9)

    hdr = (
        f"  {'Message':<{col_msg}}  {'State':<{col_st}}  "
        f"{'Expected':<{col_exp}}  {'Actual':<{col_act}}  "
        f"{'Path':<{col_path}}  Result"
    )
    sep = "  " + "-" * (col_msg + col_st + col_exp + col_act + col_path + 20)

    lines = [
        "",
        sep,
        "  CLASSIFY INTENT — CLASSIFICATION REPORT",
        sep,
        hdr,
        sep,
    ]
    for r in rows:
        flag = "OK" if r["match"] == "PASS" else "XX"
        lines.append(
            f"  {r['message']:<{col_msg}}  {r['state']:<{col_st}}  "
            f"{r['expected']:<{col_exp}}  {r['actual']:<{col_act}}  "
            f"{r['path']:<{col_path}}  {flag} {r['match']}"
        )
    lines.append(sep)
    passed = sum(1 for r in rows if r["match"] == "PASS")
    lines.append(
        f"  Total: {len(rows)}  |  Passed: {passed}  |  Failed: {len(rows) - passed}"
    )
    lines.append(sep)
    lines.append("")
    print("\n".join(lines))
