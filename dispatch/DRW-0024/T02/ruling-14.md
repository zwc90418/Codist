# 裁定十四：`input` 没有闭集检查，别改 review_schema；差的那三行这么腾（2026-11-24T04:55+08:00）

## 1. 撤回裁定十三第 2 条：`input.lens_answer` **不需要**改 `review_schema.py`

我核了实际判据：`INPUT_FIELDS`（L318）只被 `review_schema.py:661` 用来查**必填**；
`input` 子对象**没有闭集检查**——闭集检查只存在于报告顶层（L852）与 `coverage`（L721）。
`ARTIFACT_FIELDS`/`PIN_FIELDS` 同样只查必填。

所以：**直接把 `input.lens_answer = {path, sha256, bytes_len}` 放进报告**，`review_schema.py` 一行都不改。
你担心的"变成所有报告必填"只在把字段塞进 `INPUT_FIELDS` 时成立——**不要塞**。

## 2. `agents_config.py` 只差 1 行（它正好有 1 行余量）

- `_GROUP_FIELDS` **同一行**追加 `"read_only"`（行数不变）；
- 组重建时保留它：`group["read_only"] = entry.get("read_only") is True`（**+1 行**，用掉全部余量）；
- 只读证明顺序不变：argv 含 `-s read-only`/`--sandbox read-only`/`--read-only` → `"argv"`；
  否则 `read_only is True` → `"declared"`；都没有 → 拒。

## 3. `review.py` 必须**净 ≤ 0**：先搬再写

你现在的 `run` 侧 918–925 有 8 行胶水（prior 路径解析、读字节、算 sha、diff 读取）。
把它们**搬进 `review_lenses.py`**（263 行，余量 137）成纯函数：

- `prior_binding(raw_or_path) -> (path, sha256)`；
- `diff_text(bundle_facts_or_bytes) -> str`（只解码，不算 diff）。

搬完后 `check` 用腾出的行写三件事：① 重算 `prior_report_sha256`（对 `input.prior.path` 当前字节）；
② 重算 `delta_diff_sha256`（对束的 `diff_hash`）；③ 校验 `input.lens_answer` 形状并**重读文件比对 sha256**。
任一不符 → `E_REVIEW_RECORD_STALE`，退出 2。**`review.py` 最终仍 ≤ 2052 行**。

## 4. 额外回归的两条夹具

按裁定十一第 6 条同一口径授权迁移（只改夹具与新增断言，不删用例、不放宽断言）。
回执里点名文件:行与改了什么。

## 5. 签收条件（不变）

六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 **pass / 0 findings** + `arch check` exit 0。
**本轮不要再因为额度 propose**：三处额度都已在上面算清（schema 0、agents_config 1、review.py 净 0）。
若某处仍差行，回执必须写成"差第几行、这段为什么不能搬进 review_lenses（它是纯逻辑吗）"，
否则视为可实现，请直接实现。
