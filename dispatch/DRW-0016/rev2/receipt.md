# DRW-0016 rev2 注册收据

**结论：rev2 已注册**（`drawing.validated` seq 230，`revision=2`，`reason=scope`，`drawing_hash=7eae97166b601a0bb06b485320b0758ae135763dfe31abc24d1c56895b6a5ea9`）。
机器块 `codist/drawing@7`，pin PRD-0001 rev30 / ARCH-0001 rev16；scope 22 REQ / 22 AC，12 个任务、44 步、98 个 case 全覆盖。
残留问题见 §6：14 条测试失败都是「rev2 已注册但主图纸仍未提升」造成的状态漂移，不是施工代码回归；修复它需要改本轮禁区内的 `drawings/DRW-0016.md`。

## 1. 逐条命令与退出码

| 命令 | 退出码 | 说明 |
|---|---|---|
| `py -m codist.drawing check drawings/DRW-0016.rev2.md --stage list` | 0 | 注册前自检通过 |
| `py -m codist.drawing check drawings/DRW-0016.rev2.md` | 0 | full 校验并落 `drawings/DRW-0016.rev2.json` |
| `py -m codist.drawing amend drawings/DRW-0016.rev2.md --reason scope --of 1` | 0 | scope 变更留痕；事件带 `scope_change` |
| `py -m codist.drawing check drawings/DRW-0016.md` | 0 | rev1 原件仍 pass |
| `py -m codist.impact status` | 0 | `GRANT-M5C-M6-2026-11-12` 仍覆盖 DRW-0016，hold 未挡 |
| `py -m unittest discover -s tests -t .` | 1 | 2530 条，14 条失败（见 §6） |

注册写入：`drawings/DRW-0016.rev2.json`、`drawings/REGISTRY.json`（rev2）、`ledger/current.jsonl`（seq 230）。
`scope_change.added_refs` = AC-152…AC-164 + REQ-127…REQ-139，共 26 条；`removed_refs` 为空。
`task_ids` = T01…T12。

## 2. 22 条 AC 的认领表

| AC | 任务 | cases | AC | 任务 | cases |
|---|---|---|---|---|---|
| AC-132 | T02 | 5 | AC-153 | T08 | 4 |
| AC-133 | T02 | 5 | AC-154 | T09 | 4 |
| AC-134 | T03（T06 仅复跑前提） | 3 | AC-155 | T08 | 4 |
| AC-135 | T03 | 4 | AC-156 | T12 | 4 |
| AC-136 | T04 | 2 | AC-157 | T10 | 4 |
| AC-137 | T04 | 4 | AC-158 | T10 | 5 |
| AC-138 | T05 | 6 | AC-159 | T11 | 5 |
| AC-139 | T01 | 5 | AC-160 | T11 | 5 |
| AC-140 | T01 | 8 | AC-161 | T11 | 5 |
| AC-152 | T07 | 4 | AC-162 | T12 | 4 |
|  |  |  | AC-163 | T12 | 4 |
|  |  |  | AC-164 | T12 | 4 |

98 个 `cases[].id` 都已在认领任务的某步 `expect` 里以 `AC-xxx/cN` 点名。
AC-134 同时出现在 T03 与 T06 的 traces：T03 是唯一实现认领人，T06 是 rev1 已审过的「基础设施复跑前提」，不是第二认领。

## 3. 新增 6 个任务

| 任务 | 认领 | 关键证据 |
|---|---|---|
| T07 | REQ-127 / AC-152 | `codist.review` 入口、type 闭集、能力表；`ReviewEntry` + EP-08 |
| T08 | REQ-128、REQ-130 / AC-153、AC-155 | 三轴机器算、`codist/review@2` 上限与逐字节可复现 |
| T09 | REQ-129 / AC-154 | 输入哈希、coverage、stale |
| T10 | REQ-132、REQ-133 / AC-157、AC-158 | PRD 六问 + delta 五档与合法出口 |
| T11 | REQ-134…REQ-136 / AC-159…AC-161 | ARCH macro/micro、里程碑四反模式、图纸四问 |
| T12 | REQ-131、REQ-137…REQ-139 / AC-156、AC-162…AC-164 | P0–P3 门、argue、争议三段、历史只读 |

## 4. 绑定值

- `drawing_hash`：`7eae97166b601a0bb06b485320b0758ae135763dfe31abc24d1c56895b6a5ea9`（前 8 位 `7eae9716`）。
- dry-run：`dispatch/DRW-0016/dry-run.md` 同时写 `rev2` 与 `7eae9716`。
- 占位：`reviews/DRW-0016.rev2.placeholder.json` 的 `artifact.hash` 与上面全值一致，`created_by=supervisor`。
- confirmation：`by=supervisor`、`at=2026-11-12T20:00:00+08:00`、`capability_ref=arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id`。

**关于 `by=agent` 的偏差**：任务书写的是 `confirmation.by=agent`，但 `drawing_schema.CONFIRMERS` 只接受 `operator` / `supervisor`；写 `agent` 会在 full 阶段报 `E_CONFIRMATION_BY_INVALID`。本轮按实际授权以 `supervisor` 署名并带 `capability_ref`，没有改码表。

## 5. 评审

- `codex-r1.md`：P1/P2 若干（T02 pass-with-notes 冲突、CLI 负例伪装 red、W-04/W-06/W-09 码不符、W-30 历史负例、T06 AC-134 证据）。
- `codex-r2.md`：确认 r1 多数关闭；仍留 W-06/W-09 替代码、T12 消费者接线、T02 模块责任、AC-132/c5 上游冲突。
- `codex-r3.md`：W-06/W-09 与 T02 已关闭；剩余 P1 为 T12 的 dispatch 消费者接线，P2 为 PRD c5 上游冲突。

## 6. 未能证明 / 残留

1. **14 条测试失败（状态漂移）**：2530 条中 14 条失败，全部落在 `test_arch_unblock`、`test_cli_exit`、`test_contract_e2e`、`test_install_clean_env`、`test_m5_gates`、`test_m5_integration`、`test_m5_progress`、`test_m5b_checks`、`test_next_stage`、`test_owner_handover`。原因统一：`drawings/DRW-0016.md` 仍是 rev1，registry 已是 rev2，`_latest_blocks` / progress / next 读不到最新块。把同一组 11 个模块在 HEAD `b2f0d8e` 的副本上跑是 **144 tests OK**；因此不是本轮代码回归。修复它要把 rev2 提升到 `drawings/DRW-0016.md` 并重生成 `docs/PROGRESS.md`，这超出本轮「不改 rev1 原件/计划文件」的写权，留给督导收口。
2. **T12 dispatch 消费者接线**：closure 与 registration 已有 `service → review_model#gates` 的 wiring；dispatch 的实际 API 是 `dispatch.once()`，没有 CLI 入口，且 `dispatch` 模块已被 DRW-0011/0014 声明。为避免抢属主，本图只让 `ReviewGatesConsumers` 直接调用 `once`，未声明 `dispatch#once` 的 wiring。这是 r3 的 P1，属跨图属主边界。
3. **W-06/W-09 的真实码未登记**：PRD 的 `E_AC_CASE_UNBOUND` / `E_AC_UNVERIFIABLE` 不在 `DRAWING_CODES` 闭集里；本图改用同一边真实会返回、且已登记的 `E_CMD_NOT_PORTABLE`（不可移植 case），并把码表缺口记在这里。
4. **AC-132/c5 的 PRD 文本债**：criterion 说“缺三轴的 @1 不得放行”，同名 case 命令却是 `test_c5_pass_with_notes_registrable`；本图不能改 `prd/`，只如实标注，未把它当成已证明。
5. **新测试与 red 探针尚未实现**：`tests/test_m6_review.py`、`tests/test_dispute_contract.py` 与 T07–T12 的 `.probe` 只由 `created` 覆盖，施工轮才创建；出图不执行任何 case。
6. **wiring 负例码的“真实返回”未执行验证**：@7 只判码在闭集里；本收据只能证明绑定，不能证明命令真的返回该码。
7. **T06 的 AC-134 重复 traces**：保留 rev1 合同，整条认领人仍是 T03。
