# DRW-0016 / T04+T05+T06 自评审 r1（只读审查）

你是独立评审者。**只读**：不许改文件、不许跑测试套件（会挂死）、不 Git。
仓库根 `F:\codist`。请按下面四组问题逐条给结论；每条结论用文件/行号或命令输出为证。
最后单独写一行计数：

```
P0=<n> P1=<n> P2=<n>
```

有 P0/P1 时必须写清“哪条判据、哪一行、怎么修”；P3 另列（不阻塞）。

## 本轮改了哪些文件（范围核对）

新增（只读审查时请确认没有越界）：

- `tests/drawing/__init__.py`、`tests/drawing/check_file/__init__.py`、
  `tests/drawing/check_file/no_src/__init__.py`、
  `tests/drawing/check_file/no_src/probe.py`
- `tests/drawing_selfproof/__init__.py`、`tests/drawing_selfproof/check_selfproof/__init__.py`、
  `tests/drawing_selfproof/check_selfproof/ghost/__init__.py`、
  `tests/drawing_selfproof/check_selfproof/ghost/probe.py`
- `tests/milestones/__init__.py`、`tests/milestones/check/__init__.py`、
  `tests/milestones/check/stale_pin/__init__.py`、
  `tests/milestones/check/stale_pin/probe.py`
- `tests/fixtures/audit/grant-channel/**`（PRD rev1 + REGISTRY + ARCH + impact 记录 + 自带 ledger；
  原 `arch/grants/GRANT-001.json` 原样保留）
- `dispatch/DRW-0016/T04/**`、`T05/**`、`T06/**`、`T04-T06/**`（证据/收据/报告）

**应当没有改动**：`src/**`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`（真实账本）、
`reviews/**`、`skills/**`，以及任何既有测试文件（`tests/test_*.py`、既有 `tests/fixtures/**`）。
请抽查并明确回答：有没有发现这些地方被改？如果只读审查看不到 diff，就回答“无法从只读文件判断，
但新增文件清单没有越界”，不要猜。

## ① 三条探针是否真调用被测入口并断言退出码 + 首条码

请逐条读：

1. `tests/drawing/check_file/no_src/probe.py`
   - 是否用 `subprocess` 调真实 CLI `py -m codist.drawing check … --stage list`？
   - 是否断言 `returncode == 2`、`codes[0] == "E_STEP_CMD_UNRESOLVED"`、并同时断言
     `E_AC_UNREACHABLE` 的 path？
   - 正例是否断言 `returncode == 0` 且 findings 为空，且根上没有 `src/`？
2. `tests/drawing_selfproof/check_selfproof/ghost/probe.py`
   - 是否真调用 `drawing_selfproof.check_selfproof`（不是只调 `check_entry_producers`）？
   - 是否断言 `E_ARTIFACT_UNPRODUCED` 的条数与 path？
   - 是否用 `ownership.judge_file` 证明 `is_new=True` 仍被属主判定拒？
3. `tests/milestones/check/stale_pin/probe.py`
   - 是否用真实 CLI `py -m codist.milestones check --root …` 并断言 exit 2 与首条码？
   - “账本不可读”是否断言 exit 2、stderr 首码 `E_SEGMENT_TAMPERED`、stdout 为空（不退回工作稿）？
   - 正向对照是否在同一夹具的临时副本上把账本补成已注册 rev2 后 exit 0？

**重点找**：`skipTest` / `assertTrue(True)` / 空断言 / 只断言“有 finding”而不看码 /
把异常吞掉继续绿 / 用 `assertIn(code, codes)` 代替首条码。

## ② T04 是否覆盖 done_when.fail 的三条反例

对照 `drawings/DRW-0016.md` T04 的 `done_when.fail`：

- “没有 `src/` 就把严格门短路成通过”：探针负例是否在**根上没有 src/** 的前提下仍拿到
  `E_STEP_CMD_UNRESOLVED` **和** `E_AC_UNREACHABLE`？正例是否只靠
  `architecture.modules[].path_prefix` 声明就退 0？
- “`is_new` 跳过属主判定”：`ghost/probe.py` 的 `test_is_new_file_does_not_exempt_owner_check`
  是否同时覆盖“非属主新建 → E_SCOPE_DRIFT”“属主新建 → 放行”“无主新路径 → E_OWNER_UNKNOWN”？
- “只判一侧”：是否同时有“有覆盖没声明”（DRW-0001）与“声明了没覆盖”（DRW-0002）两条，
  且命中 path 都是 `/architecture/entrypoints/0/invoke`？

## ③ `grant-channel` 夹具的小账本是否自洽、有没有指向真实账本

请读：

- `tests/fixtures/audit/grant-channel/ledger/current.jsonl`
- `tests/fixtures/audit/grant-channel/ledger/HEAD.json`
- `tests/fixtures/audit/grant-channel/prd/PRD-0001.rev1.json`、
  `prd/REGISTRY.json`、`arch/ARCH-0001.md`、`arch/impacts/*.json`、
  `arch/grants/GRANT-001.json`
- `dispatch/DRW-0016/T06/make_fixture.py`（生成器）

要核：

1. `HEAD.json` 的 `last_seq` / `last_hash` 是否等于 `current.jsonl` 最后一条的 `seq` / `hash`；
   每条 `prev_hash` 是否接上一条 `hash`；首条 `prev_hash` 是否 64 个 0。
2. `prd.registered` 的 `prd_hash` 是否等于 `prd/PRD-0001.rev1.json` 的 `prd_hash`，
   且等于按机器块重算的 `codist.canonical.prd_hash`。
3. `arch.registered` 的 `arch_hash` 是否等于 `arch/ARCH-0001.md` 机器块的
   `codist.arch_schema.content_digest`；其 `prd` pin 是否等于账本 PRD 版本。
4. impact 记录的 `pair` 是否 `PRD-0001.rev1__ARCH-0001.rev1`，`level=major`，
   `affected.milestones` 含 `M6`，`evidence.diff_sha256` 是否与记录内 diff 自洽。
5. 夹具是否**自带** ledger（相对夹具根），有没有任何事件/记录/授权指向仓库根的
   `ledger/`、`prd/`、`arch/` 或绝对路径/盘符。
6. 授权 `GRANT-001.json` 是否 `scope.milestones` 含 `M6`、`expires_at` 未过期、
   `schema=codist/impact-grant@1`。

**已知口径偏差（请判是否 P0/P1）**：

- 任务书要求 `impact status` 的账本有 `prd.registered` / `arch.registered` /
  `arch.impact.recorded` 三事件。仓里 `codist.ledger_core.EVENT_TYPES` **没有**
  `arch.impact.recorded`（影响面记录是 `arch/impacts/*.json` 文件，不是事件）。
  生成器只写两条合法事件 + 记录文件，没有伪造未登记事件类型。
- 任务书 T05 要求 `milestones#check` 的码是 `E_ARCH_STALE`。实测：
  - 计划 PRD pin 不在账本已注册版本里 → `E_MS_PRD_MISMATCH /prd/rev`（本探针断言这个）；
  - `E_ARCH_STALE` 是 **drawing** 侧 `drawing_arch_pin` 的码；
  - milestones 侧的 ARCH stale 码是 `E_MS_ARCH_STALE`，且只在 `confirm` 的
    `arch_gate` 上出现；探针另有一条 `arch_gate` 用例断言它。
  请判断：探针按实际码断言（而不是把 `E_ARCH_STALE` 硬写成期望导致红）是否可接受。

## ④ 有没有改 `src/` 或既有测试

请用只读方式抽查 `src/codist/drawing.py`、`drawing_selfproof.py`、`milestones.py`、
`arch_impact.py` 是否与“实现已在仓里”一致（至少确认没有为本轮新增的探针改实现）；
抽查 `tests/test_audit_fixes.py`、`tests/test_audit_impact_channel.py` 是否未被改。
若无法只读判断，请明确说“无法判断，未见到新增文件清单包含它们”。

## 证据位置（只读，不必跑）

- `dispatch/DRW-0016/T04/run/01..04-*.out`、`T05/run/01..03-*.out`、
  `T06/run/01..03-*.out`、`T04-T06/run/90..97-*.out`
- 对应 `run/gates.log`（每行 `exit=` + `sha256=`）
- `dispatch/DRW-0016/T06/run/02-grant-status.out` 的通道表（通道④必须“可用”）

## 输出格式

1. 四组问题逐条结论（文件:行或输出片段）。
2. P0/P1/P2/P3 清单（每条：判据 → 证据 → 修法）。
3. 最后一行 `P0=<n> P1=<n> P2=<n>`。
