"""把 T02 的裁定十三摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定十三（先读 dispatch/DRW-0024/T02/ruling-13.md）——两个闭集都"同行追加"

1. **只读证明**（`agents_config._GROUP_FIELDS` 同行追加 `"read_only"`，行数不变）：`review_channel` 按顺序判
   ① 组 `argv` 含 `-s read-only` / `--sandbox read-only` / `--read-only` → 可证明只读；
   ② 显式 `read_only: true`；③ 都没有 → **拒绝**并给 fix。允许 `defaults.review` 一次性声明；
   没声明的组仍拒（故意，不默认"大概只读"）。报告记 `reviewer.channel={provider,model,group_index,read_only:"argv"|"declared"}`。
2. **作答收据**（`review_schema.INPUT_FIELDS` 同行追加 `"lens_answer"`，行数不变）：形状
   `{path, sha256, bytes_len}`，指到 `dispatch/<drawing>/<task>/review-runs/<round>/lens-answer.json`；
   形状校验放 `review.py` 的 check（T04 再接管）。**`code_bundle` 的 materials 口径一字不改**（你的判断对，采纳）。
3. **本轮必须修完的 P1**：`check` 重算 `prior_report_sha256`（对 `input.prior.path` 当前字节）与
   `delta_diff_sha256`（对束的 `diff_hash`），任一不符 → `E_REVIEW_RECORD_STALE` 退出 2；
   作答持久化 + `input.lens_answer` + `check` 重读比对；只读证明 + 两条反例。
4. 写集**增加** `src/codist/agents_config.py`、`src/codist/review_schema.py`，两者**只许净 ≤0 行**追加；
   其余额度不变。做不到就 propose 给精确缺口，不许删注释/空行凑数。
5. 签收条件：六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 **pass / 0 findings** + `arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T02/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定十三" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
