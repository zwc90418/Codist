# T02 裁定三：`codist/discipline@1` —— 项目确认的纪律清单合同

- 时间：2026-11-24T00:15+08:00
- 依据：T02 第 3 轮停手成立。`doctor` 的规则块只给四态与 digest，**不给规则编号集合**，
  块外追加 `R999` 也仍 `OK`；拿它当 AC-19 的"已确认清单"是假证据。

## 1. 合同（M8b 新增，记 `M8B-DRW0024-REV2`）

项目级文件 `arch/discipline.json`，schema `codist/discipline@1`：

```json
{"schema": "codist/discipline@1",
 "confirmed": true,
 "confirmed_by": "operator",
 "confirmed_at": "2026-11-23T01:45+08:00",
 "capability_ref": "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签",
 "rules": ["M1", "R1", "R2", "...", "R22"],
 "note": "本仓沿用 AGENTS.md 的 R1–R22 + M1 作为已确认基线"}
```

判定（`review_lenses` 的纯函数，CLI 注入读到的对象）：

- 文件缺失 / 不可解析 / `confirmed != true` / `rules` 为空 → `state = "unconfirmed"`
  → `BLOCK_CONFIRM_REQUIRED`，**不产出 arch 栏 finding**；
- `confirmed == true` 且 `rules` 非空 → `state = "confirmed"`；finding 的 `rule` 必须 ∈ `rules`，
  否则拒收（`E_FIELD_OUT_OF_RANGE`，文案点名"rule 不在已确认清单"）；
- **不回退**成"默认 R1–R22 视为确认"；缺失就是缺失。

## 2. 本仓的确认件（我先落，你只读）

我落 `arch/discipline.json`（R1–R22 + M1，`confirmed_by: operator`，授权出处=操作员夜间全链授权），
`review run --type code` 与 arch 透镜在真实根上因此是 `confirmed`。

## 3. 你（T02）要交付

1. `src/codist/review_lenses.py`：加 `discipline_state(payload: Mapping) -> {"state", "rules"}` 纯函数
   （domain，不读盘；盘上读取由 CLI 传入）；
2. `review run` 在 arch 透镜前读 `arch/discipline.json` 并注入；未确认时按上面第 1 条阻塞；
3. `tests/test_review_lenses.py`：AC-19 的 case 用未确认夹具（missing / `confirmed:false` / 空 `rules`）断言阻塞；
   另加一条"rule ∉ 清单即拒"；
4. `tests/test_review_channel.py` 夹具：临时根写一份已确认 `arch/discipline.json`（R1–R22 + M1），原路径仍退出 0。

## 4. 不变

授权集、六条 AC 与其余硬点不变；`M8B-DRW0024-REV2` 追加本合同的图纸落点（due=M8b 收口前）。
