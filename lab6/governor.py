#!/usr/bin/env python3
"""Lab 6 - Mo rong tuy chon: Execution Governor dang may trang thai.

Chi dung thu vien chuan. Mo phong vong lap agent duoc bao boi mot bo dieu khien nam
NGOAI LLM: so buoc toi da (MAX_GOVERNOR_LOOPS), ngan sach token gia lap, so lan thu lai
co backoff, va trang thai FAILED co thong bao cho nguoi dung.

LLM va cong cu deu la gia lap (khong goi mo hinh that). Chay:  python3 governor.py
"""
from dataclasses import dataclass, field
from enum import Enum

MAX_GOVERNOR_LOOPS = 8        # so buoc toi da cua vong lap agent
TOKEN_BUDGET = 4000           # ngan sach token gia lap cho mot yeu cau
MAX_RETRIES = 2               # so lan thu lai toi da cho mot loi goi cong cu
BACKOFF_BASE_SECONDS = 0.5    # backoff luy thua: 0,5 s -> 1 s (o day chi tinh, khong ngu that)


class State(Enum):
    PLANNING = "PLANNING"
    CALLING_TOOL = "CALLING_TOOL"
    DONE = "DONE"
    FAILED = "FAILED"


@dataclass
class Session:
    state: State = State.PLANNING
    loops: int = 0
    tokens_used: int = 0
    backoff_waited: float = 0.0
    pending_tool: str = ""
    reason: str = ""
    completed: list = field(default_factory=list)
    log: list = field(default_factory=list)


class FakeLLM:
    """LLM gia lap: de xuat lan luot cac cong cu trong ke hoach, moi lan goi ton token.
    never_done=True mo phong LLM khong bao gio tra loi 'hoan thanh'."""

    def __init__(self, plan, tokens_per_call=300, never_done=False):
        self.plan, self.tokens_per_call, self.never_done = list(plan), tokens_per_call, never_done

    def next_action(self, completed):
        remaining = [t for t in self.plan if t not in completed]
        if remaining:
            return remaining[0], self.tokens_per_call
        if self.never_done:
            return self.plan[-1], self.tokens_per_call      # cu doi goi lai cong cu cuoi
        return "DONE", self.tokens_per_call


class FakeTools:
    """Cong cu gia lap. Ten nam trong `broken` thi luon loi."""

    def __init__(self, broken=()):
        self.broken = set(broken)

    def call(self, name):
        if name in self.broken:
            raise RuntimeError(f"{name}: dich vu khong phan hoi")
        return f"ket qua cua {name}"


def run(llm, tools, token_budget=TOKEN_BUDGET):
    s = Session()
    while s.state not in (State.DONE, State.FAILED):
        if s.state is State.PLANNING:
            # Gioi han duoc kiem tra TRUOC khi goi LLM, bang ma, khong phu thuoc LLM tu giac dung.
            if s.loops >= MAX_GOVERNOR_LOOPS:
                s.state, s.reason = State.FAILED, f"vuot {MAX_GOVERNOR_LOOPS} buoc"
                continue
            if s.tokens_used >= token_budget:
                s.state, s.reason = State.FAILED, f"het ngan sach {token_budget} token"
                continue
            s.loops += 1
            action, cost = llm.next_action(s.completed)
            s.tokens_used += cost
            s.log.append(f"buoc {s.loops}: LLM de xuat {action} (token da dung {s.tokens_used})")
            if action == "DONE":
                s.state = State.DONE
            else:
                s.pending_tool, s.state = action, State.CALLING_TOOL

        elif s.state is State.CALLING_TOOL:
            for attempt in range(MAX_RETRIES + 1):
                try:
                    tools.call(s.pending_tool)
                    if s.pending_tool not in s.completed:
                        s.completed.append(s.pending_tool)
                    s.state = State.PLANNING
                    break
                except RuntimeError as exc:
                    if attempt < MAX_RETRIES:
                        wait = BACKOFF_BASE_SECONDS * (2 ** attempt)
                        s.backoff_waited += wait
                        s.log.append(f"  loi: {exc}; thu lai lan {attempt + 1} sau {wait} s")
                    else:
                        s.state = State.FAILED
                        s.reason = f"cong cu {s.pending_tool} loi sau {MAX_RETRIES + 1} lan goi"
    return s


def report(title, s):
    print(f"\n=== {title} ===")
    for line in s.log:
        print(" ", line)
    print(f"  -> trang thai cuoi: {s.state.value}; so buoc: {s.loops}; token: {s.tokens_used}; "
          f"tong backoff: {s.backoff_waited} s")
    if s.state is State.FAILED:
        print(f"  -> THONG BAO CHO BAC SI: Yeu cau khong hoan thanh ({s.reason}). "
              f"Da xong: {s.completed or 'chua co buoc nao'}.")


if __name__ == "__main__":
    plan = ["summary", "drug_interaction", "scheduling_proposal"]
    report("1. Binh thuong", run(FakeLLM(plan), FakeTools()))
    report("2. Cong cu loi lien tuc (kich ban U5)",
           run(FakeLLM(plan), FakeTools(broken={"drug_interaction"})))
    report("3. LLM khong bao gio tra loi 'hoan thanh'",
           run(FakeLLM(plan, never_done=True), FakeTools()))
    report("4. Ngan sach token nho (1000 token)",
           run(FakeLLM(plan, tokens_per_call=400), FakeTools(), token_budget=1000))
