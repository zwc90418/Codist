
## rev30 干跑（A①-4b：只跑受影响的步骤）

本轮只改正文计数、T03 的 X-07/X-12 与 C-13/C-20/C-28 的断言文本、`handover` 一条、`confirmation`，
没有加删任务/步骤/交付物，所以只复跑受影响的步骤与依赖 `plan --check`/`plan --write` 的步骤。
环境：`F:\codist`、`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`、`py`（Python 3.12.9）；原始输出在
`dispatch/A1-DRW-0001/run/rev30/*.out`。

| # | 任务/步骤 | cmd | exit | 输出摘要 |
|---:|---|---|---:|---|
| 1 | T03 C-13（X-07） | `{python} -m codist.milestones check docs/MILESTONES.draft.md` | 0 | 无 stdout/stderr（零 finding）。该命令校验 `docs/MILESTONES.draft.md`：PRD pin 为 rev33（`133accf1…`）、形状合法、`validate` 逐条判「每条 REQ 恰有一个里程碑归属」；当前该文件 11 个里程碑，覆盖 PRD rev33 的 152 条 REQ。 |
| 2 | T03 C-20（X-12） | `{python} -m unittest tests.test_milestones_propose_prd` | 0 | `....` / `Ran 4 tests` / `OK`：分别断言 propose 输出含 `rev33` 与 `152 条需求`、写盘前后 `docs/plan.milestones.json` 与 `docs/MILESTONES.draft.md` 的 sha256 不变、坏 `--prd` 退 3 带 `E_MS_PRD_MISMATCH`、缺 `--prd` 回落到本仓 PRD。 |
| 3 | T03 C-28（X-14） | `{python} -m codist.milestones propose --prd prd/PRD-0001.md` | 0 | 首行 `PRD PRD-0001 rev33：152 条需求`，随后是 REQ-01…REQ-152 的建议清单；`docs/plan.milestones.json` 的 sha256 跑前跑后不变（只打印、不写盘）。 |
| 4 | T04 C-04、T03 C-05（`plan --check`） | `{python} -m codist.plan --check` | 2（期望 0） | `E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致（逐字节比对）；跑 --write 重新生成`。归因：派生读工作树的 `drawings/*.md`，本稿把 DRW-0001 升到 rev30 而账本注册仍是 rev29，派生块丢掉这张图，`docs/PROGRESS.md` 仍按 rev29 生成（A/B：改前同一命令 2026-11-17T20:37+08:00 退 0）。按授权本轮不跑 `plan --write`；注册 rev30 后由督导跑一次 `--write` 即回 0。 |
| 5 | T04 C-02、T03 C-04（`plan --write`） | `{python} -m codist.plan --write` | 未跑 | 授权明令「不跑 `plan --write`」（写 `docs/PROGRESS.md`，不在本 worker 写权内）。可观察的等价判据是第 4 条的 `--check`：它为 0 时 `--write` 的产物与现场派生逐字节相同；现在为 2 正好说明注册前不该写、注册后由督导一次写完。 |

**结论：** 受影响的 5 条命令逐条有 cmd/exit/摘要（3 条退 0；1 条退 2 且已归因到「rev30 未注册」这一可复现条件；
1 条按授权不跑并给出等价判据）。本轮没有写 `docs/PROGRESS.md`、没有注册、没有写账本、没有 Git。

rev30 / `drawing_hash = 058659a318d160753a85252a7223a092a75a43043545c26b4862aba8625e191f`（前 8 位 `058659a3`）。
