STATUS: done

# DRW-0016 / T05 报告：上游只认已注册版本 + 三方 pin

## 结论

T05 的三条证据全部 exit 0。实现未改动；本轮只补了探针包
`tests/milestones/check/stale_pin/probe.py`（4 tests）：

- 计划工作稿钉 PRD rev2、账本只注册 rev1 时，真实 CLI `milestones check` 退 2，
  stdout 首码 `E_MS_PRD_MISMATCH /prd/rev`；
- 账本不可读（半账本，只有 HEAD）时退 2，stderr 首码 `E_SEGMENT_TAMPERED`，stdout 为空，
  不退回工作稿（fail-closed）；
- 同一夹具的临时副本把账本重建到 PRD rev2 后，`check` 退 0（正向对照，证明拒绝来自 pin 身份）；
- 额外一条真实调用 `milestones.arch_gate` 的用例：计划钉 ARCH rev1、账本已注册 rev2 时，
  码 `E_MS_ARCH_STALE /arch/rev`。

真实仓库 `py -m codist.milestones check --root .` 退 0，stdout 为空。

## 证据表

| 证据 | 命令 | 退出码 | 输出 |
|---|---|---|---|
| C-01 AC-138 | `py -m unittest tests.test_audit_fixes.UpstreamPin -v` | 0（6 tests） | `run/01-upstream-pin.out` |
| C-02 AC-138/c5 | `py -m unittest tests.milestones.check.stale_pin.probe -v` | 0（4 tests） | `run/02b-stale-pin-probe.out`（最终；`02` 为 r1 前同一命令） |
| C-03 AC-138/c5 | `py -m codist.milestones check --root .` | 0（stdout 空） | `run/03-milestones-check.out` |
| 全量套件 | `py -m unittest discover -s tests -t .` | 0 | `../T04-T06/run/90-unittest-all.out`（`Ran 2777 tests` / `OK`） |
| 合批门 91–97 | plan / claims / registry / drawing16 / prd / review-debt / doctor | 全部 0 | `../T04-T06/run/91..97-*.out` |

三方 pin 对照（真实仓库：PRD 账本 rev31 `f90f4a5e…f450d` / ARCH 账本 rev17
`aa524085…a77c` / 计划与工作稿同值）与 stale-prd 夹具的逐项 hash / seq 见 `receipt.md` §3。

## 自评审

| 轮次 | 文件 | P0 | P1 | P2 | P3 |
|---|---|---|---|---|---|
| r1 | `../T04-T06/codex-r1.md` | 0 | 0 | 0 | 1（正向对照 docstring 没写全“重建账本”步骤） |
| r2 | `../T04-T06/codex-r2.md` | 0 | 0 | 0 | 0（P3 已修） |

## 已知边界

1. **任务书写的码是 `E_ARCH_STALE`，与实现不一致**：`milestones#check` 对计划 PRD pin
   与账本不一致用的是 `E_MS_PRD_MISMATCH`；`E_ARCH_STALE` 是 drawing 侧
   `drawing_arch_pin` 的码；milestones 侧 ARCH stale 的码是 `E_MS_ARCH_STALE`，且只在
   `confirm` 的 `arch_gate` 上出现。探针按实际码断言，没有伪造 `E_ARCH_STALE`；
   r1 评审已判定该处理可接受（P0=0 P1=0 P2=0）。
2. “账本不可读”用既有的 `tests/fixtures/audit/stale-prd-ledger-broken/`（只有 HEAD、
   缺 current 段），没有改夹具。
3. 探针文件名是 `probe.py`，不在 `unittest discover` 默认 pattern 内；全量套件仍是
   **2777**，探针由任务书给的显式命令执行。
4. 正向对照在 tempfile 里重建账本，不写仓库真实 `ledger/`。

## 没碰的目录 / 没 Git

没碰 `src/`、`prd/`、`arch/`、`drawings/`、真实 `ledger/`、`reviews/`、`skills/` 与既有测试；
没 Git（没有 add / commit / reset / checkout / clean）。
