# A7 DONE（M4.5 链完整性）

- `status: done`
- 日期：2026-11-06
- 仓库：`F:\codist`，分支 `main`，`HEAD=d7902b2`
- 账本：**175 条**（开工 175，完工 175，**0 新事件**）
- 全量测试：**2147 条 OK**（基线 2104 + 新增 43）
- codex：`round1` P0=0/P1=3/P2=1 → 四条修复 → `round2` **ACCEPT，P0=0/P1=0/P2=0**

## 交付物

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `prd check --fail-on` + `tests/test_prd_fail_on.py` | 默认 0；真实 PRD 指定 `E_AC_UNREACHABLE` 退 **3**；未知/空码退 2；`--strict` 语义不变 |
| 2 | `drawing registry rebuild` + `tests/test_drawing_registry_rebuild.py` | 真实仓库 `--check` **0**（95 条）；默认跑完 registry 无 diff；幂等；默认写回在写者锁内 |
| 3 | `ledger_shapes.py` + `tests/test_event_payload_shapes.py` | 36 类全覆盖；175 条真实事件逐条过；`ledger verify --full` **0**；`PayloadSchemaError` 结构化区分输入错误/链损坏 |
| 4 | `tests/test_ledger_lock_process.py` | 真两进程；持锁 `E_LEDGER_BUSY`；`terminate()` 后不死锁；`verify --full` 退 0 |

## 收据

全部实跑输出在 `dispatch/M4/A7/logs/`：

- `prd-check-default.txt` → exit 0；`prd-check-fail-on.txt` → exit **3**；
  `prd-check-unknown-code.txt` → exit 2，首行 `E_FAIL_ON_UNKNOWN`；
- `registry-check.txt` → exit 0（95 条）；`registry-rebuild.txt` → exit 0；
  `git-diff-registry.txt` **0 字节**；
- `ledger-verify-full.txt` → exit 0；`ledger-count.txt` → 175；
- `drawing-stage-list.txt` → 13 图全 0；`drw-0014-full.txt` → exit 0；
- `full-tests-round3.txt` → `Ran 2147 tests ... OK`；
- `git-status.txt` / `git-diff-stat.txt` → 只有允许文件；`drawings/`、`prd/`、
  `arch/`、`docs/plan.milestones.json` 无 diff。

## codex

- `codex-round1.md`：REVISE（P1-1 重建未持锁；P1-2 重复事件漏 `prd.hash`；
  P1-3 payload 错误不可结构化区分；P2-1 JSON 漏纯字节漂移）。
- `codex-round2.md`：**ACCEPT**，四条全部 CLOSED，P0=0 / P1=0 / P2=0。

## 已知状态（交给督导收口）

- `closure check --milestone M4 --json` 在开工时是 `ok:true/closed:true/
  event_digest_matches:true`（2104 条测试）。完工后 `ok:true/closed:true/gaps:[]`，
  但 `event_digest_matches:false`：M4 的任务证据含 `unittest discover`，新增 43 条
  测试后 `content_digest` 漂移，而 seq175 的 `evidence_digest` 按设计不变。
  本轮按派工 **0 账本事件、不重收口**；M4 的 re-close 由督导在收口轮处理。
- `docs/capability-baseline.json` 增 4 条新 CLI 能力（`--fail-on`、`registry`、
  `rebuild`、`--check`），`total` 320 → 324，测试冻结摘要同步更新；旧条目未动。
- `docs/TODO.md` **未动**，留给督导改四项状态。

## 不做（派工 §8）

不改图纸/PRD/ARCH/计划；不重收口；不写 `milestone.closed`；不做 M5 评审机器；
不实现 `prd confirm`、`register --json` 人类版、DRAWING 样例、L1.5；不放宽判据、
不静默忽略未知键。
