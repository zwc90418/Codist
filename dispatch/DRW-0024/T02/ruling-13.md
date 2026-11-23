# 裁定十三：只读证明与作答收据，都用"同一行追加"的最小 schema 扩展（2026-11-24T04:20+08:00）

两条都成立。解法不是绕过 schema，而是**最小合法扩展**：两个闭集都只在**同一行内**追加一项，
行数不变（棘轮只按行数判），校验逻辑放到能容纳它的模块里。

## 1. 只读证明：优先 argv，其次显式声明（`agents_config._GROUP_FIELDS` 同行追加）

- `_GROUP_FIELDS` 追加 `"read_only"`（**同一行**，行数不变）；`agents_config.py` 余量只有 1 行，别超。
- **证明顺序**（`review_channel` 实现，写进注释与回执）：
  1. 组的 `argv` 里含只读开关（`-s read-only`、`--sandbox read-only`、`--read-only` 任一）→ **可证明只读**；
  2. 否则看显式声明 `read_only: true`；
  3. 两者都没有 → **拒绝**，message 给可执行 fix（"给该组加 `read_only: true`，或在 argv 里加 `-s read-only`"）。
- **legacy 迁移口径**：允许在 `defaults.review` 段一次性声明（作用于 review 用组）；
  没声明的组仍被拒——这是**故意的**：宁可让旧配置显式迁移，也不默认"它大概是只读的"。
- 报告记 `reviewer.channel = {provider, model, group_index, read_only: "argv" | "declared"}`，
  `check` 校验它非空且与实际使用组一致。

## 2. 作答收据：独立字段 `input.lens_answer`（`review_schema.INPUT_FIELDS` 同行追加）

- `INPUT_FIELDS` 在同一行追加 `"lens_answer"`（行数不变）；`review_schema` 只放行该字段，
  **形状校验**放 `review_check`（`review.py`，你已有余量）与 T04 的 `review_report`。
- 形状：`{"path": "dispatch/<drawing>/<task>/review-runs/<round>/lens-answer.json",
  "sha256": <64 位小写 hex>, "bytes_len": <正整数>}`。
- **不动 `code_bundle`**：束的 `materials` 口径一字不改（`code_bundle.py:166` 的比较因此不受影响）——
  你上一条判断正确，采纳。

## 3. 本轮你必须修完的 P1（不再往后推）

1. `check` 重算 `prior_report_sha256`（对 `input.prior.path` 的当前字节）与 `delta_diff_sha256`
   （对束的 `diff_hash`）；**任一不符 → `E_REVIEW_RECORD_STALE`，退出 2**。你两次复现的"篡改后仍退 0"
   必须变成"篡改后退出 2"。
2. 作答文件持久化 + `input.lens_answer` 落盘 + `check` 重读比对。
3. 只读证明按第 1 条实现，并补反例：未声明的组被拒、argv 含 `-s read-only` 的组通过。

## 4. 范围与额度

写集**增加** `src/codist/agents_config.py`、`src/codist/review_schema.py`——两者都**只许净 ≤ 0 行**的追加。
其余额度不变（`review.py` ≤+14、`review_channel.py` ≤+18、`review_lenses.py` ≤400、`review_model.py` 净 ≤0）。
若某处追加确实做不到净 ≤0：**propose 并给精确缺口**（哪一行、需要加什么），不要删注释或空行凑数。

## 5. 签收条件

六条 case + 六个方法名 + 8 项 P1 的成对反例 + 自评审 **pass / 0 findings** + `arch check` exit 0
（不新增 `E_ARCH_RATCHET*`），缺一不签。
