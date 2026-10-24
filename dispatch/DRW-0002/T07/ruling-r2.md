# T07 第 11 轮审查裁决（R2 修轮）

> 督导裁决，2026-10-25 00:20 +08。审查方：codex（`dispatch/DRW-0002/review-round11-codex.md`，判**不能收**：2 条 p1）。
> 我逐条复现：**两条 p1 都成立**，另外我又找到一个同族的洞（`rev1` 会被 `rev10` 命中），一并修。

## 0. 我的复现

| # | 反例 | 实测 | 应然 |
|---|---|---|---|
| p1-1 | `schema=codist/drawing@1` 的 baseline 任务（`must_not` 空 + 交付物 `kind: "command"`） | `[]` | 两个 `E_BASELINE_MUST_NOT` |
| 对照 | 同一个块改成 `@2` | 两个都报 | 对 |
| p1-2a | 处置表同一编号两行：`\|1\|open\|` 再 `\|1\|已处置\|` | `[]` | 报（最后一行不该覆盖"未处置"） |
| p1-2b | 缺口编号重复：`1. x` + `1. y`，只处置一次 | `[]` | 报（编号重复时无法判定覆盖） |
| 我加的 p1-3 | dry-run 写 `rev10`，块是 `revision: 1` | `[]` | 报"不是这一稿"（`rev1` 是 `rev10` 的子串） |

## 1. 本轮必修（F1–F4）

### F1（p1）baseline 约束**对所有 schema 版本**生效，没有 `@1` 豁免

- 删掉按 `schema` 版本跳过 baseline 判定的分支：无论 `@1`/`@2`，`kind: "baseline"` 的任务都判「`must_not` 含不得改实现」与「交付物不许 `kind: "command"`」。
- 这会打红 T01 的 `tests/test_drawing_contract.py:test_baseline_kind_is_accepted`（它用 `minimal_drawing()` 的 `@1` 块、`must_not` 里没有那句话）。**授权改这一处**：在该测试里把 `block["tasks"][0]["must_not"]` 设成 `["不得改实现"]` 再断言 `validate(block) == []`——只加这一行，不改期望、不改 `minimal_drawing`。这符合 REQ-45 的原文（它没有给 `@1` 开例外）。
- 若改完 C-06 仍红，或需要动 `tests/drawing_support.py`，**停下写 proposal**。

### F2（p1）编号与处置重复按"最严格"判

- **缺口编号重复**（同一段落里同一编号出现多次）→ 报 `E_DRY_RUN_OPEN`，message 写"编号重复，无法判定逐条处置"。
- **处置表同一编号多行** → 取**最严格**：任一行处置为空/含 `未处置`/`待定`/`TODO`/`open`，该缺口就是未处置（不许"最后一行覆盖"）。
- 反例进测试：上面两条各一条，外加"编号 1、2，处置只给 1"必须报 2。

### F3（p1）稿次匹配要有 token 边界

- `rev<revision>` 必须是**独立 token**：`rev1` 不能命中 `rev10`/`rev12`；实现用 `(?<![0-9A-Za-z])rev<rev>(?![0-9])`。`drawing_hash` 前 8 位的匹配保持不变（十六进制串本身不容易撞）。
- 反例进测试：`rev1` 块 + `rev10` 记录 → 报；`rev1` 块 + `rev1` 记录 → 不报；`rev1` 块 + `rev-1` → 报。

### F4（p3）收据

- §3.3 的「baseline @1 只读兼容不跳」改成 F1 之后的事实（所有版本都判）。
- §4 补"编号重复 / 处置重复 / token 边界"三条。
- 追加 `## §R2`：F1–F3 逐条、授权改的那一行、复跑（C 表、`--require-checks`、两图、全量、`scope_drift`）。

## 2. 授权文件

`src/codist/drawing_relations.py`、`tests/test_drawing_relations.py`、`tests/test_drawing_contract.py`（**仅 `test_baseline_kind_is_accepted` 里加一行 must_not**）、`dispatch/DRW-0002/T07/receipt.md`。
**禁止**：`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、`drawing.py`、`drawing_schema.py`、`drawing_checks.py`、`drawing_codes.py`、`tests/drawing_support.py`、别的任务文件。

## 3. 复跑

全量、C-01…C-06、`--require-checks`、两图 `drawing check`、`plan --check`、`ledger verify --full`、`portability --all`；`scope_drift` 自审（基线 `a59eec3`）逐条点名——这轮会多一条 `tests/test_drawing_contract.py`（T01 的路径，本裁决授权），单独写明。

§R2 结尾写 `R2 完成`；收据最后一行仍 `T07 回执结束。`
