# A6b 派工：三张图升 `@6` + ARCH pin + ref rev28 + T03/expected

## 0 角色与目标

你是 codist 被督导派工的施工会话，**只做 A6b**。产出 3 份**候选图纸**（不要直接改 `drawings/**`）：

1. `DRW-0001` rev28：`@6` + `arch` pin；修 `ledger_recover` 模块 id 与 ARCH 不一致；T03 收据补 rev28、`expected[]` 收紧一条（绑 `run`）。
2. `DRW-0002` rev25：`@6` + `arch` pin；EP-09/EP-10 的 `ref{DRW-0001,25,...}` 升到 rev28；T11 历史文字（REQ-73）顺手改。
3. `DRW-0003` rev16：`@6` + `arch` pin；EP-03 的 `ref{DRW-0001,25,...}` 升到 rev28。

## 1 环境

- 仓库根 `<仓库根>`；`$env:PYTHONPATH="<仓库根>\src"`。
- 必读：`drawings/DRW-0001.md`/`DRW-0002.md`/`DRW-0003.md`、`src/codist/drawing_arch_pin.py`、`drawing_schema.py`（`@6`）、`declarations.py`、`docs/DRAWING-CODES.md` §8.5、`arch/ARCH-0001.md`（rev3，`arch_hash=42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`）、账本 seq152、`dispatch/M3/A3/DRW-0004.rev5.candidate.md`（`@5` 候选写法参考）、`dispatch/M3/A4/report.md` §7（`ledger_recover` 提醒）、`dispatch/M3/ROADMAP-2026-11-04.md` A6b。

## 2 硬边界

- **不写 Git**；**不写账本**；**不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`**。
- 候选写到 `dispatch/M3/A6b/DRW-000X.revN.candidate.md`（整份 md）；`dispatch/DRW-000X/dry-run.md` 只追加 rev28/25/16 干跑段。
- 不改旧测试期望；不放宽检查；不删 AC/交付物/步骤。
- 只改 `dispatch/M3/A6b/**`、`dispatch/DRW-0001|0002|0003/dry-run.md`（追加）。

## 3 候选内容

### 3.1 通用
- `schema: codist/drawing@6`；`architecture.arch = {"arch_id":"ARCH-0001","revision":3,"hash":"42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab"}`。
- 保留原 scope/tasks/steps/wiring/forbidden；只做下述改动。
- `confirmation` 先不要写（督导注册时按新 hash 签）。

### 3.2 DRW-0001 rev28
- `revision: 28`、`@6`、ARCH pin。
- 模块 id `ledger_recover` → `_ledger_recover`（`path_prefix` 仍是 `src/codist/_ledger_recover.py`；A4 已确认 ARCH 里是 `_ledger_recover`）。
- T03/D-05 的 `shape` 改成覆盖 rev24/26/27/28 的复跑收据；不删原交付物。
- T03 的 `expected[]`：把一条只写 prose 的收据改成 `kind:"machine"` + `run:"<真实存在的 C-xx>"` + 断言命令/退出码；不要伪造不存在的 run id。若无法在不改步骤的前提下绑定，保留原条目并在报告里写明“仍剩 1 条 prose，owner=supervisor，下次升版”。
- 跑 `py -m codist.drawing check --stage list dispatch/M3/A6b/DRW-0001.rev28.candidate.md --root <仓库根>`，应 `pass` / exit 0。

### 3.3 DRW-0002 rev25 / DRW-0003 rev16
- `@6` + ARCH pin；EP-09/EP-10（0002）、EP-03（0003）的 `ref.revision` 升到 **28**（`entrypoint` 不变）。
- 0002 的 T11 `declarations.created[0].reason` 里“REQ-73 的收据”改成当前语义（REQ-61/AC-78 的数据来源），不改变量结构。
- 0002 的 EP-11 `ref{DRW-0004,...}` 可保持 rev4（已注册）或升 rev5（已注册）；选一个并说明理由。
- 因为 rev28 尚未注册，`drawing check --stage list` 对 0002/0003 可能报 `E_ENTRY_REF_UNKNOWN_REVISION`；这是预期。可先用 `ref.revision=25` 的临时副本验证其它改动，最终交付仍写 28，并在报告里写明“督导先注册 0001 rev28，再复跑 0002/0003”。

## 4 codex review

写 `dispatch/M3/A6b/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/A6b/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A6b/codex.md -
```

模型 `gpt-6-astra`、强度 `high`，不是 `gpt-6-astra-high`。让 codex 只读评审：`@6`/pin 是否正确、ref 是否真指向 rev28、`ledger_recover` 修法、T03/expected 是否真绑 run、有没有删/缩 scope/交付物/步骤、候选是否可注册。有 findings 就改，重复到无 P0/P1。

## 5 报告

`dispatch/M3/A6b/report.md`：结论、三份候选路径、`check --stage list` 结果、codex P0/P1/P2、`git status`（不得有 drawings/prd/reqdiscuss/arch/ledger 改动）、给督导的注册顺序（先 0001 rev28，再 0002/0003）。

## 6 验收

1. 三份候选齐全；0001 候选 `check --stage list` exit 0。
2. codex 无 P0/P1。
3. 无 Git/账本/图纸/PRD/reqdiscuss/arch 改动。
