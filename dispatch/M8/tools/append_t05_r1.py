"""把 T05 的派工裁定接到 prompt 末尾，并落一份 ruling-1.md（幂等）。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

ADD = """## 督导裁定（T05 派工前置，四轮 T04 的教训直接落在这里）

1. **写集外的 `dispatch/**` 禁令的例外**：你只能写 `dispatch/DRW-0024/T05/report.md` 与
   `dispatch/DRW-0024/T05/review-r*.json` 两类路径；其余 `dispatch/**` 仍然禁写，`reviews/**`、`ledger/**` 一字不碰。
2. **报告交接方式**：`run_worker` 用 `codex -o` 把**你最后一条聊天消息**写进 `report.md`。
   所以最后一条消息必须是**完整回执本体**（结论 → 三条命令与退出码 → 骨架最小填充实证 → c2 五类违规证据 →
   四张卡行数实测 → skills 口径未动 → 自评审轮次与结论 → 未做项），末行 `STATUS: done` 或 `STATUS: propose`。
   在会话里另外写一份 `report.md` 会被你自己的最后一条消息覆盖。
3. **HEAD 绿、现在必须绿**：`py -X utf8 -m unittest tests.test_doctor tests.test_scaffold` 在 HEAD（`ec9a6b7`）
   全绿；你改完必须仍全绿。任何测试从绿变红都是 P0 级缺陷，不许写成"已知副作用"。
4. **自检硬门**（写 `STATUS: done` 之前必须实跑并贴 exit）：
   `tests.test_teaching_cards.TeachingCards`、`tests.test_doctor`、`tests.test_scaffold`、
   `tests.test_worker_entry`、`tests.test_arch_rubric`、`py -m codist.arch check arch/ARCH-0001.md`（exit 0，
   无新增 `E_ARCH_RATCHET*`）。任一条红 → 写 `STATUS: propose` 并说清差什么。
5. **骨架必须从权威派生**：schema 版本、上游 id/rev/hash、`mode`/`stage` 只能从 `codist.drawing`/`codist.next`
   的既有解析结果取，不许在 `teaching_cards.py` 里复制常量表。c1 的判据是"骨架 + 最小业务值填充"能过对应校验，
   并在临时目录里用真实校验器证明——不是拿你自己手写的成品过校验。
6. **四张卡的行数口径不变**：`worker/*.md` 现在是 9 行薄壳，写到 ≤60 行；`skills/**` 的 200/50 口径一字不动，
   你若为了让 doctor 变绿而去改 skills，视为越权。
"""

r1 = ROOT / "dispatch/DRW-0024/T05/ruling-1.md"
if not r1.exists():
    r1.write_text(ADD, encoding="utf-8", newline="\n")

prompt = ROOT / "dispatch/DRW-0024/T05/prompt.md"
text = prompt.read_text(encoding="utf-8")
if "督导裁定（T05 派工前置" not in text:
    prompt.write_text(text.rstrip("\n") + "\n\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
