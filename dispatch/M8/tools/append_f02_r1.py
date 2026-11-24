"""把 F02 的裁定一接到 prompt 末尾（幂等）。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

ADD = """## 督导裁定一（授权两处场外文件，其余不变）

你停得对：新增 `E_AMEND_DROPS_ACCEPTED` 之后，码表契约与门禁存活用例都必须跟着动，而这两处不在原写集里。
**授权补进写集**（只这两个，别顺手改别的）：

1. `docs/DRAWING-CODES.md` —— 给 `E_AMEND_DROPS_ACCEPTED` 补一行契约（码名、触发条件、remedy、闭集归属），
   格式与相邻行一致，不重排既有行。
2. `tests/test_gate_liveness.py` —— 该码若属 `human_decision_only`，把 `test_human_decision_remedies_are_executable_not_readonly_diagnostics`
   的期望条数从 8 改成 **9**，并给它补一段**真实可执行**的 remedy 实跑（退 0），风格照抄既有 8 条的写法；
   若它不属于人工裁决，就说明为什么不用改，并在回执里贴 `STATE_GATES` 的判定依据。

**不许**为了让那条用例变绿而把它改成"跳过新增码"、也不许把 8 硬编成 `len(...)` 之外的弱断言——
条数要写实数，新增码必须真的被覆盖。

其余签收条件不变：5 条必测用例 + 定向回归全绿、`arch check` 无阻塞、`drawing.py` ≤ 1533、
`arch/ratchet.json` 未改、不写 Git/账本。做完把自评审跑到 `pass`，写 `STATUS: done`。
**报告交接**：`run_worker` 用 `codex -o` 把你的最后一条聊天消息写进 `report.md`，
所以最后一条消息必须是完整回执本体。
"""

prompt = ROOT / "dispatch/M8/REPAIR-01/F02/prompt.md"
text = prompt.read_text(encoding="utf-8")
if "督导裁定一" not in text:
    prompt.write_text(text.rstrip("\n") + "\n\n" + ADD, encoding="utf-8", newline="\n")
(ROOT / "dispatch/M8/REPAIR-01/F02/ruling-1.md").write_text(ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
