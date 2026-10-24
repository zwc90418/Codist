# 派工记录：DRW-0002 / T06

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` **rev14**（`953991a6…`，seq 60） |
| 任务 | **T06**「doctor 环境判定与可移植性」（`depends_on: [T01]`，`HANDOVER`: `dsh_bridge → T06`） |
| 任务书 | `dispatch/DRW-0002/T06/prompt.md` |
| DSH 会话 | `session-3d735903-22e9-4b39-9e1c-ef5ab1341a04` |
| 派工时刻 | 2026-10-24 22:10 +08（`14:10Z`） |
| 基线 | `3ef8d72`（653 tests OK / 0 skip，工作树干净） |
| 前置 | T01–T05 全 accepted（T05 复核见 `dispatch/DRW-0002/T05/review.md`） |

## 1. 范围

- 交付 D-01…D-05；C-01…C-06；`scope_drift` 自审。
- 允许写：新建 `src/codist/doctor.py`、`src/codist/portability.py`、`tests/test_doctor.py`、`tests/test_portability.py`、5 份夹具/豁免表；`dsh_bridge.py` 只加 `credential_state`；8 份 docs（`writes`）；`AGENTS.md` 第 10 行（`modified`）。
- 禁止：`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、码表、`drawing.py`、`ownership.py`、`prd_revision.py`、共享夹具、别的任务的文件。

## 2. 六条硬约束

1. `dsh_bridge` 是移交模块：只新增 `credential_state`，既有签名与投递不动，`tests/test_dsh_bridge*.py` 继续全绿。
2. 凭据红线：任何输出/夹具/日志/提交信息都不许有凭据值，只报 `set`/`unset`；离线三态用夹具 + `--credentials`，不看真实宿主（真实自检归 REQ-59/M2）。
3. 离线：不联网、不建会话、不重启 DSH、不写状态文件或缓存。
4. 退出码：缺项 `E_DOCTOR_MISSING` 与扫描命中 `E_PORT_*` 都退 2；参数错误退 3。
5. 豁免表只认代码/夹具里的必要字面量，带 `reason` 与 `due`；文档路径一律清理，不进豁免表（X-03：清理后判据面 0、冻结计数非 0）。
6. 收据带 `scope_drift` 自审（基线=开工 HEAD）。

## 3. 判定口径（任务书 §5 钉死）

盘符/绝对路径/主机名/明文凭据四类命中；回环地址不算泄漏；豁免条目缺 `reason`/`due` 或 `due` 过期即拒；`--all` 用 `git ls-files` 并排除 `dispatch/**`、`reqdiscuss/**`；`.tmp-secret.txt` 不在判据里、不许删。

## 4. 派工后

1. 收 `T06/receipt.md` → 督导复跑 C-01…C-06 + `scope_drift` + 全量。
2. 派 codex 通道做整体审查（第 6 轮：验 T06 + 看凭据/豁免面）。
3. 我的复核 + 未决/风险处置 → 再定 T07。
4. T07 收口后立即开 R15 批次（操作员指令，见 `docs/HANDOFF-SUPERVISOR.md` §6）。

## 5. 会话

（派工后回填）
