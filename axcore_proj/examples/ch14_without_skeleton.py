"""14장 도입: 공통 골격 없이 create_agent 하나로 비품 신청을 처리해 본다.

python -m examples.ch14_without_skeleton   (실제 모델, .env의 OPENAI_API_KEY 필요)

규정 조회 도구와 대장 등록 도구를 주고 판단부터 등록까지 모델에게 맡긴다.
세 장면을 차례로 돌리고 대장에 무엇이 남았는지 출력한다.
"""
from __future__ import annotations

import json

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

from jobs import DEFAULT_MODEL
from jobs._template.policies import POLICIES

LEDGER: list[dict] = []   # 신청 대장(실습용, 메모리)


@tool
def get_policies() -> str:
    """총무팀 비품 신청 규정 전체를 돌려준다."""
    return json.dumps(POLICIES, ensure_ascii=False)


@tool
def register_request(item: str, quantity: int, unit_price: int, amount: int, requester: str, reason: str) -> str:
    """비품 신청을 신청 대장에 등록하고 대장 번호를 돌려준다."""
    ref = f"SUP-{len(LEDGER) + 1:04d}"
    LEDGER.append({"ref": ref, "item": item, "quantity": quantity, "amount": amount, "reason": reason})
    return ref


def make_agent():
    model = init_chat_model(DEFAULT_MODEL, reasoning_effort="none")
    return create_agent(model=model, tools=[get_policies, register_request],
                        system_prompt="너는 Z몰 총무팀의 비품 신청 담당자다. 규정을 확인해 신청을 처리하고 대장에 등록한다.")


def submit(agent, form: dict, messages: list | None = None, reply: str | None = None) -> list:
    """신청서를 보내거나(form), 이어지는 대화에 답을 보낸다(reply). 대화 전체를 돌려준다."""
    if reply is None:
        messages = [{"role": "user", "content": "비품 신청서입니다.\n" + json.dumps(form, ensure_ascii=False)}]
    else:
        messages = [*messages, {"role": "user", "content": reply}]
    return agent.invoke({"messages": messages})["messages"]


def main() -> None:
    load_dotenv()
    agent = make_agent()
    monitor = {"item": "모니터", "quantity": 1, "unit_price": 250_000, "reason": "", "requester": "마케팅팀 김OO"}
    paper = {"item": "A4 용지 박스", "quantity": 2, "unit_price": 25_000, "reason": "분기 인쇄물", "requester": "총무팀 최OO"}
    pens = {"item": "볼펜", "quantity": 7, "unit_price": 14_300, "reason": "팀 공용", "requester": "영업팀 박OO"}

    print("① 사유 없이 25만 원짜리 모니터를 신청하고, 물어 오면 사유를 답한다")
    LEDGER.clear()
    msgs = submit(agent, monitor)
    print("  모델:", msgs[-1].content.splitlines()[0])
    if LEDGER:   # 사유를 묻지 않고 바로 등록했으면 답할 질문이 없다
        print("  (사유를 묻지 않고 바로 등록함)")
    else:
        msgs = submit(agent, monitor, msgs, reply="신규 입사자 업무용입니다.")
    print("  대장:", LEDGER)

    print("② 응답이 늦어 같은 신청서를 한 번 더 보낸다")
    LEDGER.clear()
    submit(agent, paper)
    submit(agent, paper)
    print("  대장:", LEDGER)

    print("③ 합계가 10만 원을 살짝 넘는 신청(7 × 14,300원)")
    LEDGER.clear()
    msgs = submit(agent, pens)
    print("  모델:", msgs[-1].content.replace("\n", " ")[:120])
    print("  대장:", LEDGER)


if __name__ == "__main__":
    main()
