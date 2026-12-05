# A5 派工：`drawing@6` ARCH pin 门 + `check_registration` + OWNERS 副作用

## 0 角色与目标

你是 codist 被督导派工的施工会话，**只做 A5 这一轮**。目标：
1. 升 `codist/drawing@6`：新的首次注册必须带 `architecture.arch{arch_id,revision,hash}`，pin 到已注册 ARCH；
2. 注册/`check --stage full` 增加 fail-closed：ARCH 未注册、pin 缺失、hash 不符、pin 过期、图纸模块/层不在 ARCH 里 → 拒；
3. `prd_revision scan`（或等价只读扫描）能报“图纸 pin 的 ARCH 已过期”；
4. 修 `check_registration` 在“候选稿未注册”时误报 `E_OWNER_DUPLICATE`；
5. 修 A4 复核发现的“单图 `drawing check` 重写全局 `OWNERS.json`”；
6. 自己调 codex 只读 review 到无 P0/P1，写报告。

**不要注册任何真实图纸**；测试用临时 root / fixture。不要改 `drawings/**`、`prd/**`、`reqdiscuss/**`、账本、Git。

## 1 环境

- 仓库根 `<仓库根>`；先设 `$env:PYTHONPATH="<仓库根>\src"`。
- 必读：
  - `drawings/DRW-0001.md`…`DRW-0010.md` 的 `@5` 块（只读，不能改）；
  - `src/codist/drawing_schema.py`、`declarations.py`（`LATEST_SCHEMA`/`register_check`）、`drawing.py`（`load_referenced_drawings`/`load_registered_entrypoints`）、`drawing_audit.py`、`drawing_checks.py`、`ownership.py`、`prd_revision.py`；
  - `arch/ARCH-0001.md`（rev3，`codist/arch@2`，`arch_hash=42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`）与账本 seq152 `arch.registered`；
  - `docs/DRAWING-CODES.md` §8.5/§8.17、`docs/TODO.md` A4 复核发现三条、`dispatch/M3/ROADMAP-2026-11-04.md` A5。
- 不读/打印凭据；不重启 DSH。

## 2 硬边界

- **不写 Git**；**不写账本**（不跑 `drawing check --stage full`、`arch register`、`closure confirm`、任何 `--write`；测试用 tmp root）。
- **不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/ARCH-0001.md`**。
- 不改已有测试期望来“过”；不放宽检查；不删 AC/码/fix。
- 只改 `src/**`、`tests/**`、`docs/DRAWING-CODES.md`（新码登记）、`dispatch/M3/A5/**`。
- 若必须新增公开码/开关/子命令，必须同时有 REQ/AC 或图纸 infrastructure 依据；本轮的 `@6` 依据是 REQ-82/AC-101（“ARCH 钉版本；变更使图纸失效”），在报告里写清。

## 3 任务

### 3.1 `drawing@6`
- `drawing_schema` 支持 `@6`；`@1–@5` 只读兼容；`@6` 必填 `architecture.arch{arch_id, revision, hash}`（hash 64 hex；arch_id `ARCH-\d{4}`）。
- `LATEST_SCHEMA=6`；首次注册（新 `(id,rev)`）必须 `@6`；`@5` 老图仍可 `check --stage list` / `audit`。
- `@5` 块出现 `arch` 仍按未定义字段拒（`E_FIELD_UNKNOWN`），旧语义不扩。

### 3.2 ARCH pin 门
- 在 `drawing check --stage full` / `register_check` 路径：
  - 读 `arch.registered` 事件（按 `arch_id,revision`）→ 不存在 `E_ARCH_PIN_UNKNOWN`；
  - 读 `arch/<id>.md` 正文块，按 `arch_register` 同口径算 hash → 与 pin.hash、事件.arch_hash 三方一致；不一致 `E_ARCH_PIN_HASH`（或复用既有码，报告说明）；
  - pin.revision < 最新 `arch.registered` revision → `E_ARCH_STALE`（block；旧 `@5` 不判）；
  - `architecture.modules[].id` 必须 ∈ ARCH `modules[].id`，`layers[].id` ∈ ARCH 六层闭集；未知 → 新码（`E_ARCH_MODULE_UNKNOWN` / `E_ARCH_LAYER_UNKNOWN`）。
- `audit`：`@5` 老图按声明版本体检（不要因缺 `arch` 报错）；`@6` 才跑 pin 门；`as_if_schema` 要如实。
- `prd_revision scan`：增加只读“ARCH 过期”报告（图纸 pin revision < 最新 ARCH revision），不写盘。

### 3.3 `check_registration` 与 OWNERS
- `check_registration`：把 `registered=ownership.registered_ids(root)` 传给 `handover_map`（A4/TODO 的已知修法），补回归测试（同轮多图：一张已起草未注册，另一张指向它，不报假 `E_OWNER_DUPLICATE`）。
- 单图 `drawing check` 不再把全局 `OWNERS.json` 压成该图视角：改为 merge/全量重建，或单图 check 不写全局 OWNERS；补测试（跑单图前后 OWNERS 条目数不减少）。

### 3.4 测试
- 新增 `tests/test_drawing_arch_pin.py`（或等价）：
  - `@6` 正例（用真实 `ARCH-0001` 正文 + 临时 ledger 的 `arch.registered` 事件）；
  - 缺 pin、错 hash、未注册 ARCH、stale、未知模块/层；
  - `@5` 老图 `audit` 仍 0；
  - `@6` 拒绝 `@5` 块补 `arch` 的绕过。
- 新增/扩展 `check_registration`、OWNERS 回归。
- 全量 `py -m unittest discover -s tests -t .` OK。

### 3.5 codex review
写 `dispatch/M3/A5/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/A5/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A5/codex.md -
```

模型 `gpt-6-astra`、强度 `high`，不是 `gpt-6-astra-high`。让 codex 只读评审：`@6` 是否真 fail-closed、pin 三方 hash 是否都能核、`@5` 是否真兼容、模块/层集合判是否合理、`check_registration`/OWNERS 修法是否真、测试是否假绿。有 findings 就改，重复到无 P0/P1（目标无 findings）。

### 3.6 报告
写 `dispatch/M3/A5/report.md`：
- 结论；新码/新字段；`@5` 老图 list/audit 结果；测试数；
- 改了哪些文件；codex P0/P1/P2 与处置；
- `git status --porcelain` 实际输出（不得有 drawings/prd/reqdiscuss/ledger/arch 改动）；
- 给督导的 B1 提示：M3 新图 `@6` 的 `arch` pin 写法、`ARCH-0001` rev3 hash。

## 4 验收

1. 目标测试 + 全量测试 OK。
2. 9 张老图 `drawing check --stage list` / `audit` 全 exit 0（只读）。
3. `dispatch/M3/A5/{report.md,codex.md,codex-task.md}` 齐全。
4. 无 Git/账本/`drawings/**`/`prd/**`/`reqdiscuss/**`/`arch/ARCH-0001.md` 改动。
