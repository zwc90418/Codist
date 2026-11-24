"""把 T05 的裁定二接到 prompt 末尾，并落一份 ruling-2.md（幂等）。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

ADD = """## 督导裁定二（撤回我自己写错的两处，其余不变）

你停得对，两处都是我的笔误，不是合同冲突。**以图纸与 PRD 为准**：

1. **回归门禁**：`tests.test_scaffold` **不存在**（HEAD 与工作树都只有 `tests/test_scaffold_gate.py`，
   我刚才核过）。把证据里这一条改成
   `py -X utf8 -m unittest tests.test_scaffold_gate`（8 例，HEAD 绿，改完必须仍绿）。
2. **C-03 方法名以图纸为准**：`tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve`
   （`drawings/DRW-0024.md:1429`，PRD `AC-192/c2` 的 `verify.cases[1].cmd` 逐字相同）。
   我在派工书里写的 `..._and_rejects_violations` **撤回**。
3. 写集一字不变：`src/codist/teaching_cards.py`（新建）、`tests/test_teaching_cards.py`（新建）、
   `src/codist/scaffold.py`、`src/codist/doctor.py`、`worker/{arch,code,management,requirements}.md`。
   **不许**为兼容去新建 `tests/test_scaffold.py`。
4. 其余不变：C-01 必须先红（真实失败，不是 `ModuleNotFoundError` 那种"文件还不存在"的探针失败——
   C-01 是"测试存在、调真实接缝、因目标断言失败"）；c2 五类违规各一条 subTest；
   四张卡各 ≤60 行且首段安全阀/红线/四步/≤5 条实证坑齐备；`skills/**` 口径不动；
   自评审 P0/P1/P2 清零再写回执；回执最后一条消息就是回执本体，末行 `STATUS: done`。
"""

r = ROOT / "dispatch/DRW-0024/T05/ruling-2.md"
if not r.exists():
    r.write_text(ADD, encoding="utf-8", newline="\n")

prompt = ROOT / "dispatch/DRW-0024/T05/prompt.md"
text = prompt.read_text(encoding="utf-8")
if "督导裁定二" not in text:
    prompt.write_text(text.rstrip("\n") + "\n\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
