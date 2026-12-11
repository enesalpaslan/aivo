"""pytest eklentisi: her testin `req` etiketlerini ve sonucunu JSON'a yazar (T17.2).

TRACE_OUT=out.json pytest -p pytest_reqs   (PYTHONPATH'te bu klasör)
"""

import json
import os
from typing import Any

import pytest

_tests: dict[str, dict[str, Any]] = {}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        reqs: list[str] = []
        for mark in item.iter_markers("req"):
            reqs.extend(str(a) for a in mark.args)
        _tests[item.nodeid] = {"reqs": sorted(set(reqs)), "outcome": "not-run"}


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    entry = _tests.get(report.nodeid)
    if entry is None:
        return
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        entry["outcome"] = report.outcome  # passed / failed / skipped


def pytest_sessionfinish(session: pytest.Session) -> None:
    out = os.environ.get("TRACE_OUT")
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(_tests, f, ensure_ascii=False)
