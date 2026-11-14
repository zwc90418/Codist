# DRW-0016 / T04 + T05 + T06（合批）：四条缺失探针 + 一组夹具

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

本轮把三张图任务合批，因为**实现都已在仓库里**，缺的只有四件东西：三个探针包、一组夹具。
逐任务仍要各自的收据与证据目录，不许合并成一份糊过去。

| 任务 | 认领 | 现状（我实测） |
|---|---|---|
| T04 | AC-136 / AC-137（REQ-112 / REQ-113） | C-01 `AcResolvability` 绿、C-02 `EntryProducer` 绿；**C-03 / C-04 红**：`tests.drawing` / `tests.drawing_selfproof` 整棵不存在 |
| T05 | AC-138（REQ-114） | C-01 `UpstreamPin` 绿、C-03 `codist.milestones check --root .` 绿；**C-02 红**：`tests.milestones` 整棵不存在 |
| T06 | AC-134（REQ-110，N1 基础设施复跑前提） | C-01 `test_audit_impact_channel` 绿、C-03 `WaiverGrant` 绿；**C-02 红**：`codist.impact status --root tests/fixtures/audit/grant-channel` 退 2，`E_IMPACT_MISSING`（该夹具只有 `arch/grants/GRANT-001.json`，没有 `(prd, arch)` 对） |

## 一、要做的事

### T04（两件）

1. **`tests/drawing/check_file/no_src/probe.py`**（连同每层 `__init__.py`）：
   用 `tests/fixtures/audit/no-src/`（已有：`DRW-0001.md` + `docs/plan.milestones.json` + `prd/PRD-9001.md`，没有 `src/`）
   证明**缺源码树不再短路**：声明不足以判定可解析性时，`drawing#check_file` 拒绝、
   首行码 `E_STEP_CMD_UNRESOLVED`；再补一条「声明足够（`modules[].path_prefix` 能判定）即放行」的正例。
   命令行证据走真实 CLI（`py -m codist.drawing check <该夹具图纸> --stage list`），断言退出码，不断言文案。
2. **`tests/drawing_selfproof/check_selfproof/ghost/probe.py`**（连同每层 `__init__.py`）：
   用 `tests/fixtures/audit/ghost-entry/`（已有两份图 `DRW-0001.md`/`DRW-0002.md`、`prd/PRD-9002.md`）
   证明**入口生产者双向判**：`-m` 模块在 `modules` 里声明但没人 `created` 时拒（`E_ARTIFACT_UNPRODUCED`）；
   `is_new` 变体**不豁免**；反向「有任务覆盖但没 modules 声明」也拒。
   只读，不写仓库账本。

### T05（一件）

3. **`tests/milestones/check/stale_pin/probe.py`**（连同每层 `__init__.py`）：
   用 `tests/fixtures/audit/stale-prd/`（已有 `docs/MILESTONES.draft.md` + `prd/PRD-0001.md` + 自带小账本）
   证明计划工作稿的 pin 与账本已注册版本不一致时 `milestones#check` 退 2、码 `E_ARCH_STALE`；
   再补「账本不可读时不退回工作稿（fail-closed）」一条。断言退出码与码，不读网络。

### T06（一件）

4. **补完 `tests/fixtures/audit/grant-channel/`**，让
   `py -m codist.impact status --root tests/fixtures/audit/grant-channel` 退 0 并显示通道④可用：
   按 `tests/fixtures/impact/lower-bound-bad/` 的形状补齐 `prd/PRD-0001.rev1.json` + `prd/REGISTRY.json` +
   `arch/ARCH-0001.md`（+ `arch/impacts/…json` 记录）+ 自带 `ledger/`（`prd.registered` / `arch.registered` /
   `arch.impact.recorded` 三事件，哈希链自洽），再保留现有的 `arch/grants/GRANT-001.json`
   （`scope.milestones` 含 M6、未过期）。**夹具内的小账本**用既有夹具的写法生成，不要手拼 hash。
   不许把这个夹具指向真实仓库账本。

## 二、硬规矩

1. 只写：`tests/drawing/`、`tests/drawing_selfproof/`、`tests/milestones/`（三个新包）、
   `tests/fixtures/audit/grant-channel/`、`dispatch/DRW-0016/T04*/`、`T05/`、`T06/`。
2. **不碰 `src/`**：四种行为都已实现且已绿，红的是探针/夹具缺失。若你判断必须改实现，
   先写 `dispatch/DRW-0016/T04-T06/propose.md`（`propose(repair|fix-only|continue)` + 理由）再停。
3. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`。
4. 不 Git（不 add/commit/reset/checkout/clean）。
5. 不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256，`ANNOTATION` 不写精确时刻）。
6. **不许 skipTest、空断言、`assertTrue(True)`，不许改既有测试让它们变绿**。
7. 探针先**真实调用**，再断言退出码与码；拿不到期望行为就让它红（这就是红收据），不要写宽断言。
8. 报告只能在评审产物落盘后写：`codex-r*.md` 存在前只写 `blocked.md`；`report.md` 首行 `STATUS: done`。

## 三、要读的文件

- `drawings/DRW-0016.md`（rev4）的 T04 / T05 / T06：`deliverables`、`steps`、`done_when.fail`、`must_not`。
- `prd/PRD-0001.md` 的 AC-136 / AC-137 / AC-138 / AC-134 原文（cases 命令逐字）。
- `src/codist/drawing.py`（AC 可解析门、`E_STEP_CMD_UNRESOLVED`）、`src/codist/drawing_selfproof.py`
  （`E_ARTIFACT_UNPRODUCED`）、`src/codist/milestones.py`（pin 核对、`E_ARCH_STALE`）、
  `src/codist/arch_impact.py` + `src/codist/impact.py`（通道表、`status` 读什么）。
- 写法样板：`tests/prd/check_file/negative/probe.py`（真实 CLI + 退出码 + 首行码；夹具放 tempfile）。
- 夹具样板：`tests/fixtures/impact/lower-bound-bad/`（完整 root：prd 两版 + REGISTRY + arch + impacts + ledger）。

## 四、证据（各任务独立 `run/`；每条 `> run/NN-*.out 2>&1`，按硬规矩 5 追加 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8

:: T04 -> dispatch/DRW-0016/T04/run/
py -m unittest tests.test_audit_fixes.AcResolvability -v                  > run/01-ac-resolvability.out 2>&1
py -m unittest tests.test_audit_fixes.EntryProducer -v                    > run/02-entry-producer.out 2>&1
py -m unittest tests.drawing.check_file.no_src.probe -v                   > run/03-no-src-probe.out 2>&1
py -m unittest tests.drawing_selfproof.check_selfproof.ghost.probe -v     > run/04-ghost-probe.out 2>&1

:: T05 -> dispatch/DRW-0016/T05/run/
py -m unittest tests.test_audit_fixes.UpstreamPin -v                      > run/01-upstream-pin.out 2>&1
py -m unittest tests.milestones.check.stale_pin.probe -v                  > run/02-stale-pin-probe.out 2>&1
py -m codist.milestones check --root .                                    > run/03-milestones-check.out 2>&1

:: T06 -> dispatch/DRW-0016/T06/run/
py -m unittest tests.test_audit_impact_channel -v                         > run/01-impact-channel.out 2>&1
py -m codist.impact status --root tests/fixtures/audit/grant-channel      > run/02-grant-status.out 2>&1
py -m unittest tests.test_audit_fixes.WaiverGrant -v                      > run/03-waiver-grant.out 2>&1
```

口径：以上 10 条全部 exit 0。T06/02 的 stdout 里**通道④必须是「可用」**，并把整段贴进收据。

合批的门（在 `dispatch/DRW-0016/T04-T06/run/`）：

```bat
py -m unittest discover -s tests -t .                > run/90-unittest-all.out 2>&1
py -m codist.plan --check                            > run/91-plan.out 2>&1
py -m codist.claims check                            > run/92-claims.out 2>&1
py -m codist.drawing registry rebuild --check        > run/93-registry.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md      > run/94-drawing16.out 2>&1
py -m codist.prd check prd/PRD-0001.md               > run/95-prd.out 2>&1
py -m codist.review_debt check                       > run/96-review-debt.out 2>&1
py -m codist.doctor                                  > run/97-doctor.out 2>&1
```

全量基线 **2777 tests**（`Ran 2777` / `OK`），你新增的测试会让这个数字变大；报告里写实际数字。
`prd check` 是 exit 0（契约债已登记基线，warn 不算失败）。

## 五、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①三条探针是否真调用被测入口并断言**退出码+首行码**，
有没有把 `assertTrue(True)`/`skipTest`/宽断言混进去；②T04 的两条是否覆盖 `done_when.fail` 里
「缺 src/ 短路」「is_new 豁免」「只判一侧」三个反例；③`grant-channel` 夹具的小账本哈希链是否自洽、
有没有指向真实账本；④有没有改 `src/` 或既有测试。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T04-T06/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T04-T06/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 六、回执

- `dispatch/DRW-0016/T04/receipt.md`、`T05/receipt.md`、`T06/receipt.md`：逐条命令 → 退出码 →
  对应 AC 的哪条 case；T04 写出两份夹具的拒绝码与点名位置；T05 写出 PRD / ARCH / 计划三方 hash 对照；
  T06 写出 `status` 的通道表前后对照。各自末尾写「没碰的目录」「没 Git」。
- 三份 `report.md`（各首行 `STATUS: done`）：结论、证据表、评审计数、已知边界。
- 全部写完后发一条：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T04+T05+T06 done: dispatch/DRW-0016/T04/report.md, T05/report.md, T06/report.md"`
