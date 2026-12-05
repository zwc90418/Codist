"""把 T02 的裁定十五（rev30 已注册后的新额度）接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定十五（先读 dispatch/DRW-0024/T02/ruling-15.md）——rev30 已注册，额度是真的了

1. **ARCH rev30 已注册**（`arch.registered` seq 394，`arch_hash=c9ed2391…`，四轮独立评审 pass 后才落账）。
   新额度（`arch/ratchet.json` 带 approval，`due=M8@2026-12-31`）：
   `review.py` 2052/**2102**、`review_model.py` 616/**647**、`review_schema.py` 976/**1016**、
   `review_channel.py` 1371/**1415**、`review_lenses.py` 386/400；`agents_config.py` 400/**400 硬限**。
   **不要再为凑行数搬代码**；`arch check` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。
2. **本轮必须清零的 5 项 P1**：① 同 dispatch 已有候选时 `--prior-review` 必填，省略即 `E_FIELD_MISSING`；
   ② `input.prior` 同时绑 `{report_sha256, answer_sha256}`，作答按字节核对；③ `check` 以实参路径为准，
   报告声明路径与实参不一致即拒；④ 每轮用**当轮束快照** `review-runs/<dispatch_id>/<round>/code-bundle.json` 复验，
   缺快照即 stale，不得回落 live 束；⑤ 候选/束快照/作答全按 `review-runs/<dispatch_id>/<round>/` 隔离。
3. 顺带可做的 P2：trace 缺失判"覆盖不可核"、arch finding 复用 id 不得换 rule、check 比"宣称 vs 实际选中组"。
4. 签收条件不变：六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 **pass / 0 findings** + `arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T02/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定十五" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
