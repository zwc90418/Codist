# T06 第 9 轮审查裁决（R6 修轮）

> 督导裁决，2026-10-24 23:55 +08。审查方：codex（`dispatch/DRW-0002/review-round9-codex.md`，判**不能收**：1 条 p1 + 2 条 p2）。
> 我复现：p1 成立；p2-2 成立（属口径不足）；p2-3 是**我的算术写错**——R5 前的豁免表是 9 条，删 1 条后应是 8 条，我却写"应回到 9 条"。worker 恢复的那一条（3 处命中）是**必要**的：不恢复 `--all` 会红。这条我认账。

## 0. 我的复现

| # | 反例 | 实测 | 应然 |
|---|---|---|---|
| p1 | `" records:"` / `"  records:"`（`records` 根层带缩进）+ 记录键 | `set` | `unset`（canonical 要求根层缩进 0） |
| p1 对照 | `"records:"` 正常根层 / `"\trecords:"` | `set` / `unset` | 对 |
| p2-2 | `password=<A>-<B>`、`password="{A}-{B}"` | 0 命中 | 应报（组合不是单个占位） |
| p2-2 对照 | `%A%-%B%`、`$A$B`、`<A>` | 报 / 报 / 不报 | 对 |
| p2-3 | 豁免表 `tests/test_dsh_bridge_rev22.py` | 3 处命中，R5 前被删 | 必须保留（否则 `--all` 红） |

## 1. 本轮必修（F1–F3）

### F1（p1）canonical 只由一条规则判：行式走查

- **删掉** `_credential_state_text` 里 `_yaml_fields` 的 canonical 提前返回（它绕过了根层与 tab 规则）。
- canonical 的**唯一**判据：行式走查——整行取完整空白前缀（含 `\t` 的行整行进出局），键去成对引号，`records` 缩进必须为 0，且记录键的祖先栈**恰好** `[(0, "records")]`。
- `_record_keys(fields)` 保留，只服务旧的 `records/@<i>` 数组式（那是另一条兼容路径，语义写成注释）。
- 反例进测试：根层带 1 个、2 个空格的 `records` → `unset`；正常根层 → `set`；`\trecords` → `unset`；`outer → records` → `unset`；数组式 `records/@0` + `kind` → 仍 `set`。

### F2（p2）占位正则收紧内侧

- 占位全匹配改成：`^<[^<>]*>$`、`^\{[^{}]*\}$`、`^%[^%]*%$`、`^\$\{[A-Za-z_][A-Za-z0-9_]*\}$`、`^\$[A-Za-z_][A-Za-z0-9_]*$`。
- 反例进测试：`<A>-<B>`、`{A}-{B}`、`%A%-%B%`、`$A$B` 都要报；`<A>`、`{A}`、`%A%`、`$A`、`${A}` 不报。

### F3（p2）豁免表：删一条 + 恢复一条，**两条都由本裁决授权**

- 授权**保留** `tests/test_dsh_bridge_rev22.py` 条目（F1/F2 收紧后重新出现 3 处命中；不保留 `--all` 会红），`reason` 写明"旧数组式记录键夹具 + F1/F2 收紧后重新命中的字面量"。
- 计数口径写成：**R5 前 9 条 → 删 `tests/test_contract_checklist.py` → 恢复 `tests/test_dsh_bridge_rev22.py` → 现 9 条**；不要再写"回到 9 条"这种含混说法。
- 全量 `--all` 必须仍 `清理 0 处`，且逐条 0 unused。

## 2. 授权文件

`src/codist/dsh_bridge.py`（仅 `credential_state` 与其私有辅助）、`src/codist/portability.py`、`tests/test_portability.py`、`tests/test_doctor.py`、`docs/PORTABILITY-EXEMPTIONS.json`（只动 `tests/test_dsh_bridge_rev22.py` 这一条的 reason）、`dispatch/DRW-0002/T06/receipt.md`（追加 §R6）。
**禁止**：`drawing_checks.py`、`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、别的任务文件（本轮不再动 `tests/test_contract_checklist.py`）。

## 3. 复跑与收据

全量、C-01…C-06、`doctor`、`portability --all`（含冻结/清理数与逐条命中）、本轮 4+4+1 条反例、前两轮 23 条不许回退；`scope_drift` 自审（基线 `39eb451`）逐条点名授权但声明不到的路径。

§R6 结尾写 `R6 完成`；收据最后一行仍 `T06 回执结束。`
