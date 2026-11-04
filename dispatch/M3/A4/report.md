# A4 报告：ARCH-0001 rev3 + `codist/arch@2` + register 前置

> 结论：**A4 完成，可交督导注册**。`arch check` exit 0；67 个现状模块 + 5 个 M3 计划模块全部映射；
> `prd` 钉 PRD-0001 rev17；`@1` 只读兼容、`@3` 拒绝；codex 三轮评审最终 `P0=0 / P1=0 / P2=0`。
> 本轮**没有**跑 `arch register`、没有写 Git/账本，没有改 `drawings/**`、`prd/**`、`reqdiscuss/**`。

## 1. 验收结果

| 项 | 结果 |
|---|---|
| `py -m codist.arch check arch/ARCH-0001.md` | **exit 0**，输出为空；连跑两次输出逐字节相同（确定性） |
| schema | `codist/arch@2`；`prd = {id: PRD-0001, rev: 17, hash: fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447}` |
| 模块 | 现状 **67**（`src/codist/*.py`，不含 `__init__.py`）+ M3 计划 **5**（`flow_model`/`flow`/`dispatch`/`note`/`evaluate`）= **72**；无漏、无重复 |
| 组件 / 层 | **13 / 6**；每个模块恰好一个组件 + 一个合法层；正文 §2.1 的 67 行与机器块逐行一致 |
| `current_state` | **15** 条断言 / **32** 个证据点；每条都带真实 `path` + `line`，无越界 |
| 驱动 / ADR | D1–D10（priority 按正文优先级，budget 可测）；ADR 12 条旧 + ADR-013 = **13** |
| 全量测试 | `Ran 1368 tests in 110.467s` / **OK**（exit 0） |
| 账本 | 无写入：仍 151 条、head seq 151、`arch.registered` 0 条 |

## 2. 改了哪些文件

| 文件 | 变更 |
|---|---|
| `arch/ARCH-0001.md` | rev2 → rev3：`@2` + `prd` pin；42 → 67+M3 映射；`current_state` 只留现状；新增目标态/差距/迁移切片/退役；驱动补全；ADR-013；棘轮按实测更新 |
| `src/codist/arch_schema.py` | `SCHEMA=codist/arch@2`；`REQUIRED` 加 `prd`；`prd` 形状校验；`validate_read`（@1 只读）；`check_prd`（registry 存在/hash/最新 rev）；`@3` 及未知拒绝 |
| `src/codist/arch_evidence.py` | 现状证据强制 `path+line`；新增 `check_prd_pin`（读 `prd/REGISTRY.json`，fail-closed） |
| `src/codist/arch_model.py` | 只改 docstring 的“42 模块”为“每个模块”（codex P2） |
| `tests/test_arch_schema.py` | `@2` 正例、缺 `prd`、错形状、`@1` 只读、`@3` 拒绝、pin 正/反例 |
| `tests/test_arch_evidence.py` | 强制 line、pin 正例/错 hash/未知 rev/坏 registry、`@1` 跳过 pin |
| `tests/test_arch_register.py` | `@2` 注册 + 幂等 + payload 带 `prd`；`@1` 禁止注册、错 hash、钉旧 rev 拒绝 |
| `tests/test_arch_e2e.py` | e2e 夹具升 `@2` + registry；断言不变 |
| `dispatch/M3/A4/**` | `codex-task.md`、`codex.md`（最终）、`codex.round1/2.md`、`report.md` |

> 旧测试的断言（注册成功/幂等/拒绝/事件数）没有放宽；只把夹具从 `@1` 升到新契约 `@2`，
> 并新增负例。没有改 `arch check` 的通过条件去放行。

## 3. codex 评审与处置

| 轮 | 结果 | 主要 findings | 处置 |
|---|---|---|---|
| round1 | P0=0 / **P1=4** / P2=2 | ①证据缺 line；②驱动 scenario/budget 与正文不符；③`drawing_checks` 标 domain 却 import ownership/pathlib；④用 TODO 证明“42→67”现状 | ①强制 file+line，manual.jsonl:1；②逐行对齐 D1–D10（含 priority 与 D8 文本）；③重分类 `drawing_checks` 为 service，并补全 V6/V7 allowlist；④删掉该历史断言，缺口留在 §12 G-6 |
| round2 | P0=0 / **P1=2** / P2=0 | ①`arch_evidence.py:46` 不是实际读盘行；②用路线图证明“M3 模块尚未实现” | ①三处改引 `:49`（`target.read_text`）；②断言收窄为“已列入 B2–B5 计划（实现状态归 §12 T7/G-6）” |
| round3 | **P0=0 / P1=0 / P2=0** | 未发现未处置 P0/P1 | 最终确认：67+5 覆盖、表格/块一致、13/6 层、prd hash、15 条证据、`arch check` exit 0、无 `arch.registered` |

P2 处置：`arch check` 未接线 drivers/layers/ADR/棘轮 → **不修**（要改 `arch_register.py`，超出 A4 允许改动面），
已在 §4 写“本轮明确延期项”、§12 G-2、§13 第 6 条三处声明，不冒充已接线。

## 4. 全量测试

```
$env:PYTHONPATH="<仓库根>\src"
py -m unittest discover -s tests -t .
...
Ran 1368 tests in 110.467s
OK
```

（exit 0。测试里出现的 `E_PROGRESS_*`/`E_SRC_*` 是负例夹具的预期输出，不是失败。）

## 5. `git status --porcelain -uall` 实际输出

```
 M arch/ARCH-0001.md
 M src/codist/arch_evidence.py
 M src/codist/arch_model.py
 M src/codist/arch_schema.py
 M tests/test_arch_e2e.py
 M tests/test_arch_evidence.py
 M tests/test_arch_register.py
 M tests/test_arch_schema.py
?? dispatch/M3/A4/codex-task.md
?? dispatch/M3/A4/codex.md
?? dispatch/M3/A4/codex.round1.md
?? dispatch/M3/A4/codex.round2.md
?? dispatch/M3/A4/dispatch.md
?? dispatch/M3/A4/prompt.md
?? dispatch/M3/A4/report.md
```

`git diff --name-only -- drawings prd reqdiscuss ledger` 输出为空：**没有** drawings/prd/reqdiscuss/账本改动；
没有 Git 提交，没有 `arch register`。

## 6. 督导注册步骤与预期

```powershell
$env:PYTHONPATH="<仓库根>\src"
py -m codist.arch check arch/ARCH-0001.md     # 预期 exit 0、无输出
py -m codist.arch register arch/ARCH-0001.md  # 只由督导执行
```

预期 `register` 返回（内容以实际为准）：

```json
{
  "ok": true,
  "arch_id": "ARCH-0001",
  "revision": 3,
  "arch_hash": "42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab",
  "event_seq": 152,
  "already": false
}
```

预期追加**恰好 1 条**事件：

- `type`: `arch.registered`
- `actor`: `{"role": "validator", "id": "codist.arch"}`
- `subject`: `{"kind": "arch", "id": "ARCH-0001", "rev": 3}`
- `payload`:

```json
{
  "arch_id": "ARCH-0001",
  "revision": 3,
  "arch_hash": "42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab",
  "prd": {
    "id": "PRD-0001",
    "rev": 17,
    "hash": "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447"
  },
  "component_count": 13,
  "module_count": 72
}
```

当前账本 head = **151**，所以预期 seq = **152**；若督导执行前有其他写者，以实际 head+1 为准。
重复执行同一份内容返回 `already: true`、不追加事件。
**注意**：`arch_register` 当前只 append 事件，不写 `arch/ARCH-0001.rev3.json` 内容快照与 registry 索引
（§5 / §12 G-1）。注册后 ARCH 的“可重建”只能靠 git 正文 + 事件 hash，不能从事件派生内容。

## 7. 已知缺口 / 交接

1. **G-1**：ARCH 注册无内容快照/索引；S6（A5 之后、M3 收口前）补。
2. **G-2**：`arch check` 未接线 drivers/layers/ADR/棘轮；本文件的数据是人工可复核，不是机器门。
3. **A5**：`drawing@6` 的 ARCH pin + `E_ARCH_STALE` 尚未实现；A5 的 pin 门按**集合**判
   （module id ∈ ARCH.modules；layer ∈ 6 层闭集），不要求逐模块 component/layer 相等。
4. **A6b**：`DRW-0001` 的模块名 `ledger_recover` 与实际文件 `_ledger_recover` 不一致；升 `@6` 时要在图里改，
   不得往 ARCH 加不存在的模块（§10 已写）。
5. **TODO §134**（“ARCH 只覆盖 42 模块”）已过时；本轮不改 TODO（不在允许改动面），请督导在收口时同步。
6. `arch_model.py` 只改了 docstring（codex P2）；无行为变化。

本轮结束，等督导确认；不派下一轮、不写 Git/账本。
