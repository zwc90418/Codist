"""把 T02 的裁定十四摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定十四（先读 dispatch/DRW-0024/T02/ruling-14.md）——额度已算清，本轮必须实现

1. **撤回裁定十三第 2 条**：`input.lens_answer` **不需要**改 `review_schema.py`。
   实测 `INPUT_FIELDS`（L318）只用于必填检查（L661），`input` 子对象**没有闭集检查**（闭集只在报告顶层 L852 与 coverage L721）。
   直接把 `input.lens_answer = {path, sha256, bytes_len}` 放进去，schema 一行不改；**不要**把字段塞进 `INPUT_FIELDS`。
2. **`agents_config.py` 只差 1 行**（余量正好 1）：`_GROUP_FIELDS` 同行追加 `"read_only"`，组重建时
   `group["read_only"] = entry.get("read_only") is True`（用掉这 1 行）。证明顺序：argv 只读开关 → 声明 → 拒。
3. **`review.py` 净 ≤ 0**：把 `run` 侧 918–925 的 8 行胶水搬进 `review_lenses.py`（余量 137）成纯函数
   （`prior_binding`、`diff_text`），腾出的行写 `check` 的三件事：重算 `prior_report_sha256`、重算
   `delta_diff_sha256`（对束的 `diff_hash`）、校验 `input.lens_answer` 并重读文件比对 sha256；
   任一不符 → `E_REVIEW_RECORD_STALE` 退出 2。**review.py 最终仍 ≤2052**。
4. 额外回归的两条夹具按裁定十一第 6 条授权迁移，回执点名文件:行。
5. **本轮不要再因为额度 propose**：三处额度都已在上面算清。若仍差行，必须写成"差第几行、这段为什么
   不能搬进 review_lenses（它是否纯逻辑）"，否则视为可实现，直接实现。
6. 签收条件不变：六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 pass / 0 findings + `arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T02/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定十四" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
