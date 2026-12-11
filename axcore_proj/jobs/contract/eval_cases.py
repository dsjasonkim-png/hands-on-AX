"""계약서 검토 평가 사례. tests/test_eval_cases.py(가짜 판단기)와 live_check.py(실제 모델)가 함께 쓴다."""
from __future__ import annotations

import tempfile
from pathlib import Path

from axcore import Ledger, build_graph

from jobs import without_reasoning

from .playbook import VERSION
from .run import CASES as DEMO_CASES
from .spec import make_spec

EXPECT = {
    "CT-001": {"outcome": "committed", "status": "needs_review"},
    "CT-002": {"outcome": "committed", "status": "needs_review"},
    "CT-003": {"outcome": "committed", "status": "completed", "approval_mode": "human"},
    "CT-004": {"outcome": "failed"},   # 입력 로더가 조항 없음으로 끊는다(LLM 호출 없음)
    "CT-005": {"outcome": "rejected", "status": "needs_review"},
    "CT-006": {"outcome": "committed", "status": "completed", "approval_mode": "human"},
}
EXPECT_DECISION = {"CT-006": {"playbook_version": VERSION}}

CASES = []
for rid, payload, replies in DEMO_CASES:
    case = {"case_id": rid, "trigger": {"request_id": rid, "payload": payload},
            "replies": list(replies), "expect": EXPECT[rid]}
    if rid in EXPECT_DECISION:
        case["expect_decision"] = EXPECT_DECISION[rid]
    CASES.append(case)


def make_graph(model=None, runtime: str | Path | None = None):
    runtime = Path(runtime) if runtime else Path(tempfile.mkdtemp(prefix="contract-"))
    return build_graph(make_spec(review_dir=runtime / "reviews", model=without_reasoning(model)), Ledger(runtime / "ledger.json"))
