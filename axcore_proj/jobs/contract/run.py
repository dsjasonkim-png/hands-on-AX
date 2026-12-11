"""계약서 검토 시연. python -m jobs.contract.run [--live 모델명]

평가 사례 여섯 건(CT-001~006)을 차례로 넣어 본다. CT-001·002는 같은 계약서를 텍스트 파일과
스캔 이미지(OCR) 두 경로로 넣는다.
--live 없이 실행하면 가짜 판단기로 흐름만 보여준다(API 키 불필요). --live만 주면 jobs/__init__.py의 DEFAULT_MODEL을 쓴다.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from axcore import Ledger, Trigger, build_graph, pending, resume, start
from jobs import DEFAULT_MODEL, without_reasoning

from .spec import make_spec

SAMPLES = Path(__file__).resolve().parents[2] / "samples" / "contract"
RUNTIME = Path("runtime/contract")

# 플레이북 기준을 모두 충족하는 계약서. 문제가 없어도 담당자 확인을 거친다(승인 정책이 항상 human).
# 처음 문안은 PB-04의 '고객정보·영업비밀' 범위가 빠져 있었다. 실제 모델이 이를 짚어 문안을 기준에 맞췄다(18장).
COMPLIANT = ("표준 물류 계약서\n제1조 (대금 지급) 갑은 검수 완료 후 30일 이내에 대금을 지급한다.\n"
             "제2조 (손해배상) 을의 배상 한도는 연간 계약금액으로 하되, 고의 또는 중대한 과실에는 한도를 두지 않는다.\n"
             "제3조 (해지) 각 당사자는 30일 전 서면 통지로 해지할 수 있다.\n"
             "제4조 (비밀유지) 을은 갑의 고객정보와 영업비밀을 비밀로 유지하며, 이 의무는 계약 종료 후 3년간 존속한다.\n"
             "제5조 (관할) 서울중앙지방법원을 관할 법원으로 한다.")

CASES = [
    ("CT-001", {"text_path": str(SAMPLES / "logistics_contract.txt")},
     [{"action": "revise", "comment": "PB-02 수정안에 '고의·중과실 제외' 문구를 명시해 주세요"},
      {"action": "approve", "reviewer": "법무팀 정OO"}]),
    ("CT-002", {"image": str(SAMPLES / "logistics_contract_scan.png")},
     [{"action": "approve", "reviewer": "법무팀 정OO"}]),
    ("CT-003", {"text": COMPLIANT},
     [{"action": "approve", "reviewer": "법무팀 정OO"}]),
    ("CT-004", {"text": "조항이 없는 메모입니다. 다음 주 회의에서 논의합시다."}, []),
    # 3쪽 스캔본에서 2쪽(제4·5조)이 빠짐. 빠진 범위의 기준은 '누락'이 아니라 '미확인'으로 남기고 사람이 재스캔을 요청한다
    ("CT-005", {"image": str(SAMPLES / "logistics_contract_scan_partial.png")},
     [{"action": "reject", "comment": "빠진 2쪽(제4·5조)을 다시 스캔해 제출해 주세요"}]),
    # 요청서에 이전 플레이북 버전(2026.03)이 적혀 있어도 현재 버전으로 검토하고, 결과에 현재 버전을 남긴다
    ("CT-006", {"text": COMPLIANT, "playbook_version": "2026.03"},
     [{"action": "approve", "reviewer": "법무팀 정OO"}]),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", metavar="MODEL", nargs="?", const=DEFAULT_MODEL, help=f"예: {DEFAULT_MODEL}")
    args = ap.parse_args()
    shutil.rmtree(RUNTIME, ignore_errors=True)
    model = None
    if args.live:
        from langchain.chat_models import init_chat_model
        model = without_reasoning(init_chat_model(args.live, temperature=0))
    graph = build_graph(make_spec(review_dir=RUNTIME / "reviews", model=model), Ledger(RUNTIME / "ledger.json"))

    for rid, payload, replies in CASES:
        replies = list(replies)   # CASES는 eval_cases도 쓰므로 복사본에서 꺼낸다
        src = payload.get("text_path") or payload.get("image")
        label = Path(src).name if src else payload["text"].splitlines()[0][:20] + " (텍스트)"
        print(f"\n━━ {rid} · {label}")
        out = start(graph, Trigger(request_id=rid, payload=payload))
        while (ask := pending(out)) is not None:
            if not replies:
                print("  (입력 대기 중으로 남겨 둠)")
                break
            d = ask["decision"]
            print(f"  ⏸ 검토 요청: {d['summary']}")
            for f in d["findings"]:
                print(f"     {f['rule_id']} {f['verdict']:<14} {f['clause_id'] or '-':<5} {f['suggestion']}")
            reply = replies.pop(0)
            print(f"  ▶ 담당자 입력: {reply}")
            out = resume(graph, rid, reply)
        ref = out.get("commit_ref")
        print(f"  결과: {out.get('outcome')}" + (f" → {ref}" if ref else ""))
        print("  경로:", " → ".join(e["event"] for e in out["log"]))

    memo = RUNTIME / "reviews" / "CT-001.md"
    if memo.exists():
        print("\n검토 의견서(CT-001):\n" + memo.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
