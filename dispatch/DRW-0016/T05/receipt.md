# DRW-0016 / T05 收据：上游只认已注册版本 + 三方 pin

> 任务：`drawings/DRW-0016.md` T05（REQ-114；AC-138 c1…c6）。
> 本文件只记**实际跑过**的命令、退出码与证据；逐条输出在 `run/*.out`，哈希在 `run/gates.log`。
> 结论：C-01 / C-02 / C-03 全部 exit 0；新探针 4 条测试全绿；全量套件 `Ran 2777 / OK`。

## 1 逐条命令 → 退出码 → AC case

| # | 命令 | 期望 | 实际 | AC case | 原始输出 |
|---|---|---|---|---|---|
| C-01 | `py -m unittest tests.test_audit_fixes.UpstreamPin -v` | 0 | **0**（6 tests OK） | AC-138/c1…c6 | `run/01-upstream-pin.out` |
| C-02 | `py -m unittest tests.milestones.check.stale_pin.probe -v` | 0 | **0**（final：`run/02b-stale-pin-probe.out` 4 tests OK；`run/02-stale-pin-probe.out` 是 r1 前同一命令输出，也 exit 0） | AC-138/c5 | `run/02b-stale-pin-probe.out` |
| C-03 | `py -m codist.milestones check --root .` | 0 | **0**（stdout 为空） | AC-138/c5（真实仓库三方一致） | `run/03-milestones-check.out` |

`gates.log` 里 `02b` 行是本轮最终行；`02` 行保留为 r1 前历史（见同文件 `ANNOTATION`）。

## 2 探针实际断言的码（口径偏差，不伪造）

任务书写 C-02 的码是 `E_ARCH_STALE`。实测实现：

| 入口 | 输入 | 实际拒绝码 | 证据 |
|---|---|---|---|
| `milestones#check` | 计划钉 PRD rev2，账本只注册 rev1 | `E_MS_PRD_MISMATCH /prd/rev` | `run/02b-stale-pin-probe.out`，同名 case |
| `milestones#check` | 账本半段（只有 HEAD，缺 current） | stderr 首码 `E_SEGMENT_TAMPERED`，exit 2，stdout 空 | 同上 |
| `milestones#check` | 临时副本把账本重建到 PRD rev2（补产物/REGISTRY/ARCH） | exit 0 | 同上（正向对照） |
| `milestones.arch_gate` | 计划钉 ARCH rev1，账本已注册 rev2 | `E_MS_ARCH_STALE /arch/rev` | 同上 |

`E_ARCH_STALE`（无 `MS_` 前缀）是 **drawing** 侧 `drawing_arch_pin` 的码，不是
`milestones#check` 的码；milestones 侧的 ARCH stale 码是 `E_MS_ARCH_STALE`，且只在
`confirm` 的 `arch_gate` 上出现（`check` 不跑那道门）。探针按实际码断言，没有把
`E_ARCH_STALE` 硬写成期望值——那会让探针红，而实现本身没有缺陷。

“账本不可读不退回工作稿”的判据：CLI exit 2、stderr 首码 `E_SEGMENT_TAMPERED`、
stdout 为空、夹具根没有生成 `docs/plan.milestones.json`。

## 3 三方 pin 对照

### 3.1 真实仓库（只读，`--root .` 退 0 的依据）

| 口径 | 来源 | revision | hash | 账本 seq |
|---|---|---|---|---|
| PRD 账本 | `prd.registered` | **31** | `f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d` | 233 |
| ARCH 账本 | `arch.registered` | **17** | `aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c` | 234 |
| ARCH 的 PRD pin | 同上 payload `prd` | 31 | `f90f4a5e…f450d` | 234 |
| 已确认计划 | `docs/plan.milestones.json` | 31 / 17 | `f90f4a5e…f450d` / `aa524085…a77c` | — |
| 计划工作稿 | `docs/MILESTONES.draft.md` | 31 | `f90f4a5e…f450d` | — |
| PRD 工作稿 | `prd/PRD-0001.md` | 31 | `f90f4a5e…f450d` | — |

三方（PRD 账本 / ARCH 注册事件 / 计划）逐字一致，所以 C-03 退 0。

### 3.2 `tests/fixtures/audit/stale-prd/`（C-02 的输入）

| 口径 | 来源 | revision | hash | 账本 seq |
|---|---|---|---|---|
| PRD 账本 | `prd.registered` | **1** | `c9d320abf7ef850a75925277518a3dca778e97bc6cf08b5369589a663db3a61e` | 1 |
| ARCH 账本 | `arch.registered` | **1** | `dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd` | 2 |
| ARCH 的 PRD pin | 同上 payload `prd` | 1 | `c9d320ab…3a61e` | 2 |
| 计划工作稿 pin | `docs/MILESTONES.draft.md` | **2** | `680fd334860abb86a22c1efe21f536af262f67b8ebf1d797815f56bb64327dc5` | — |
| PRD 工作稿 | `prd/PRD-0001.md` | **2** | `680fd334…7dc5` | — |

计划 pin 的 rev2 不在账本已注册版本 `[1]` 里，因此 `check` 必须拒；工作稿与计划自洽
（旧判据会放行）正是这条夹具要抓的 B5 场景。

## 4 证据与门

- 任务级证据：`run/01`、`run/02`、`run/02b`、`run/03`；`run/gates.log` 每行带 `exit=` + sha256。
- 全量套件：`../T04-T06/run/90-unittest-all.out` → `Ran 2777 tests` / `OK`。
  `probe.py` 不在 `unittest discover` 默认 pattern（`test*.py`）内，探针由显式命令执行。
- 合批门 `91`–`97` 全部 exit 0。

## 5 没碰的目录 / 没 Git

- 只写：`tests/milestones/`、`dispatch/DRW-0016/T05/`、`dispatch/DRW-0016/T04-T06/`。
- 没碰：`src/`、`prd/`、`arch/`、`drawings/`、真实 `ledger/`、`reviews/`、`skills/`；
  没有改任何既有测试文件。
- 没 Git：没有 add / commit / reset / checkout / clean。
