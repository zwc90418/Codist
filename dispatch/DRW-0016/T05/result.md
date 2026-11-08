# DRW-0016 / T05 结果：上游 pin 与里程碑确认（REQ-114 / AC-138 c1…c6）

## 结论

**做完了，四条退出条件全绿，AC-138 的六条 case 都是真断言。** 上游事实现在只认
「它自己引用的那一版注册登记」：`milestones check/confirm` 从账本读 pin 并与 PRD 账本、
ARCH 注册事件三方核对；PRD 新版本注册接上了锚点单调基线（删锚点/降级/判不了都拒）。

| # | 退出条件 | 结果 |
|---|---|---|
| 1 | `py -3 -m unittest tests.test_audit_fixes.UpstreamPin -v` | **0**（6/6 ok，不再是 `_pending`） |
| 2 | `py -3 -m unittest tests.test_milestones_confirm tests.test_anchor_baseline tests.test_prd_registration` | **0**（59 ok） |
| 3 | `py -3 -m codist.milestones check --root .` | **0** |
| 4 | `py -3 -m codist.prd check prd/PRD-0001.md` | **0** |

图纸 C-02：`codist.milestones check --root tests/fixtures/audit/stale-prd` → **2**
（`E_MS_PRD_MISMATCH /prd/rev: PRD-0001 rev2 不在账本已注册版本 [1] 里`）；
「账本不可读」变体 → **2**（`E_SEGMENT_TAMPERED`）。逐条输出见
`dispatch/DRW-0016/T05/exit_commands.txt`。

## 判据落在哪（代码）

- `milestones.py`：`registered_prd` / `upstream_pin_findings`。计划 pin 必须在账本里注册过
  且 hash 逐字一致；**工作稿只用于提出新版本**，与它引用的已注册版本不一致即拒；
  ARCH 注册 payload 的 `prd` pin 与 PRD 账本逐对核（三方任一侧不一致/缺失即拒）；
  读不到即拒、不回退工作稿。`check` 与 `confirm` 共用这一份判定。
- `sources.py`：`VERDICT_RANK`（只许升不许降）+ `registration_baseline`（基线缺失/不可读/
  锚点消失/降级都拒，判不了即拒）。
- `prd.py`：`register_file` 新版本分支接上 `registration_baseline`（**B4 就是这条没接**）。
  已注册版本重放不受影响（ratchet）。

## B5 的实证（不是"我觉得"）

`stale-prd` 夹具：工作稿是 rev2 且计划 pin 与它**逐字吻合**，账本只注册 rev1。
用 `git archive HEAD` 解到临时目录跑同一夹具 → **exit 0**（旧判据只看工作稿）；
本实现 → **exit 2**。这就是 B5「未注册内容被当成上游事实」的可复现反例。

## 动了哪些既有测试（三处，都是旧契约到期）

1. `test_cli_exit.py`：`test_milestones_check_does_not_read_ledger` → `..._reads_the_registered_pin`，
   并把 `milestones check` 放进 `LEDGER_COMMANDS`（半账本必须带码拒）。理由：REQ-114 c5 +
   图纸 C-02 要求 `check` 退 2，只有读账本才能判。
2. `test_milestones.py::CommandTest`：夹具根补一条真的 `prd.registered`（以前没有注册事件也能确认，
   正是 B5 的形态）；顺带把写死的 confirm `seq=[2,3]` 改成「两条 seq 连续」（多了一条注册事件）。
3. `test_prd_register.py`：覆盖门禁绿路径补 `docs/anchors.baseline.json`（新门要求基线存在）。
   被拒路径一个都没放宽。

## 全量套件的诚实交代

当前全量 `unittest discover` 有 **23 项红**，逐项与 `git archive HEAD` 的临时副本对照过，
**没有一项是这一轮引入的**：capability 基线漂移（inventory 337 vs 基线 333，`--resign` 是 T03 加的）、
`docs/PROGRESS.md` 与派工结果不同步、git 历史范围测试（工作区有其它任务未提交的 `dispatch/` 文件）、
以及别人的 `tests/test_code_capability_trace.py` 带 BOM。唯一由我引入的一处红
（`test_plan_segments` 的 `current.jsonl` 白名单）已改掉并复跑绿。

## 没做 / 边界

- 未 `git add` / `git commit`；未改 `prd/`、`arch/`、`drawings/`、`docs/`、真实 `ledger/`、
  `reviews/`、`dispatch/AUDIT-2026-11-08/`、其它任务的 T01…T04 目录。
- 未自判通过：AC-138 的 `verified` 归收口与评审。
- 一处需要督导知道的判据选择：**计划 pin 不要求"最新"，只要求"已注册且工作稿就是那一版"**。
  历史图纸钉旧版本按 REQ-37 原样有效（c3 用真实 `DRW-0015` 钉 rev22 + 账本/产物两侧 hash 证明）。

## 文件

- 收据：`dispatch/DRW-0016/T05/receipt.md`（含三方 hash 对照表与账本 seq 202/203/205/206）
- 命令输出：`dispatch/DRW-0016/T05/exit_commands.txt`
- 夹具生成器：`dispatch/DRW-0016/T05/make_fixtures.py`（幂等）、`pin_table.py`、`run_exit_commands.py`
