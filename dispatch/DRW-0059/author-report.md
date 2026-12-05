# DRW-0059 rev1 图纸起草回执（M10B 督导消费）

## 1. 结论

已完成可注册图纸候选 [DRW-0059.rev1.md](file:///F:/codist/dispatch/DRW-0059/DRW-0059.rev1.md)（`codist/drawing@7`，`milestone=M10B`，钉 `PRD-0001` rev52 与 `ARCH-0001` rev67，覆盖 `REQ-203/204/205` 与 `AC-229/230/231`）及本回执 [author-report.md](file:///F:/codist/dispatch/DRW-0059/author-report.md)。

- `codist.drawing check dispatch/DRW-0059/DRW-0059.rev1.md --root . --stage list`：**仅剩 1 条预期 `E_PLACEHOLDER_MISSING`**（占位/评审记录由督导注册前补），其余零 error、零 warning。
- 10 条 PRD case 命令经脚本逐字节核对与 `prd/PRD-0001.md` rev52 **100% 一致**，`run.id` 从 `C-01` 连续编至 `C-10`（另附 `C-11` 只读走查复用的 `DRW-0025` rev1 `EP-01`）。
- 仅写入合同允许的两个文件；其余 `src/**`、`tests/**`、`drawings/**`、`prd/**`、`arch/**`、`ledger/**`、`reviews/**` 与其他 `dispatch/**` 均未改动、未注册、未写账本、未签名。
- **并发工作树说明**：本班 20:53:28 首次自证时 `arch check` 为 **exit 0**；20:57:52 复跑时并发施工的 DRW-0056/T01 已在同工作树落盘 `src/codist/review_transport.py` 并修改 `src/codist/review_channel.py`，导致 `arch check` 报 5 条 `review_transport` 映射/归层错（均与本候选无关，本班未动上述文件）。下文原样贴出两次实跑输出。

---

## 2. 任务与 AC / Case 覆盖映射

| 任务 | kind | 依赖 | 覆盖 REQ / AC | 覆盖 Case（逐条） | 交付文件 |
| --- | --- | --- | --- | --- | --- |
| `T01` | `build` | `[]` | `REQ-203` / `AC-229` | `C-01`（AC-229/c1）、`C-02`（AC-229/c2）、`C-03`（AC-229/c3） | `src/codist/supervisor_bundle.py`（新建）、`src/codist/supervisor_wake.py`（净增 ≤0）、`tests/test_supervisor_bundle.py`（新建） |
| `T02` | `build` | `["T01"]` | `REQ-204` / `AC-230` | `C-04`（AC-230/c1）、`C-05`（AC-230/c2）、`C-06`（AC-230/c3） | `src/codist/supervisor_resume.py`（新建）、`src/codist/supervisor_wake.py`（净增 ≤0）、`tests/test_supervisor_resume.py`（新建） |
| `T03` | `fix` | `["T02"]` | `REQ-205` / `AC-231` | `C-07`（AC-231/c1）、`C-08`（AC-231/c2）、`C-09`（AC-231/c3）、`C-10`（AC-231/c4）、`C-11`（复用 `DRW-0025` rev1 `EP-01` 只读走查） | `src/codist/supervisor_dispatch_wiring.py`（新建）、`src/codist/supervisor.py`（净增 ≤0）、`src/codist/supervisor_wake.py`（净增 ≤0）、`tests/test_supervisor_dispatch_wiring.py`（新建） |

---

## 3. 10 条 PRD Case 命令逐字一致性自查表

| run.id | 任务 | PRD AC / case | `expect_exit` | 图纸 `run.cmd`（与 `prd/PRD-0001.md` rev52 逐字节比对） | 一致 |
| --- | --- | --- | ---: | --- | --- |
| `C-01` | `T01` | `AC-229` / `c1` | 0 | `{python} -m unittest tests.test_supervisor_bundle.BundleProducer.test_bundle_is_built_from_real_changes` | 是 |
| `C-02` | `T01` | `AC-229` / `c2` | 0 | `{python} -m unittest tests.test_supervisor_bundle.BundleProducer.test_same_request_replays_identical_bytes` | 是 |
| `C-03` | `T01` | `AC-229` / `c3` | 0 | `{python} -m unittest tests.test_supervisor_bundle.BundleProducer.test_changed_material_invalidates_old_bundle` | 是 |
| `C-04` | `T02` | `AC-230` / `c1` | 0 | `{python} -m unittest tests.test_supervisor_resume.Resume.test_no_decision_keeps_paused` | 是 |
| `C-05` | `T02` | `AC-230` / `c2` | 0 | `{python} -m unittest tests.test_supervisor_resume.Resume.test_denied_does_not_dispatch` | 是 |
| `C-06` | `T02` | `AC-230` / `c3` | 0 | `{python} -m unittest tests.test_supervisor_resume.Resume.test_granted_resumes_once_and_is_idempotent` | 是 |
| `C-07` | `T03` | `AC-231` / `c1` | 0 | `{python} -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_daemon_passes_dispatch_target` | 是 |
| `C-08` | `T03` | `AC-231` / `c2` | 0 | `{python} -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_subprocess_temp_outside_repo` | 是 |
| `C-09` | `T03` | `AC-231` / `c3` | 0 | `{python} -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_unreadable_dispatch_dir_does_not_block` | 是 |
| `C-10` | `T03` | `AC-231` / `c4` | 0 | `{python} -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_protected_tree_still_fails_closed` | 是 |

注：`T03` 另含 `C-11`（`{python} -m codist.supervisor check-config --json`，`expect_exit: 0`），用于走查通过 `ref` 复用的既有入口 `EP-04`（指向 `DRW-0025` rev1 `EP-01`）。

---

## 4. 实测行数与预算表

实测命令：`Get-ChildItem src/codist/supervisor*.py, src/codist/code_bundle.py, src/codist/deferred_resume.py | ForEach-Object { "$($_.Name): $((Get-Content $_.FullName).Count)" }`

| 文件 | 现状行数 | 棘轮基线 / 通用硬顶 | 目标行数 | 净增 / 净减 | 处置与理由 |
| --- | ---: | --- | ---: | ---: | --- |
| `src/codist/supervisor.py` | 400 | 通用 400 | ≤ 400 | ≤ 0 | T03 只做 CLI 薄委托至 `supervisor_dispatch_wiring.py`，不增行。 |
| `src/codist/supervisor_wake.py` | 400 | 通用 400 | ≤ 400 | ≤ 0 | T01/T02/T03 仅做薄调用替换，主体逻辑全部落入三个新模块，不增行。 |
| `src/codist/supervisor_bundle.py` | 新建 | 通用 400 | 180 ～ 280（≤ 400） | 新建 ≤ 400 | T01 新建 `service` 层模块（施工前由督导走 `arch.module.provisional` 预映射）。 |
| `src/codist/supervisor_resume.py` | 新建 | 通用 400 | 160 ～ 240（≤ 400） | 新建 ≤ 400 | T02 新建 `domain` 层纯折叠模块（零 I/O、零墙钟，施工前 `arch.module.provisional`）。 |
| `src/codist/supervisor_dispatch_wiring.py` | 新建 | 通用 400 | 180 ～ 260（≤ 400） | 新建 ≤ 400 | T03 新建 `service` 层重派窄入口与锁内重验模块（施工前 `arch.module.provisional`）。 |
| `src/codist/code_bundle.py` | 168 | 通用 400 | 168 | 0（只读） | 属主为 `DRW-0024`（无移交条目），只读复用 `build_bundle`/`verify_bundle`/`task_path`。 |
| `src/codist/deferred_resume.py` | 244 | 通用 400 | 244 | 0（只读） | 只读复用 `DrawingContext`。 |
| `src/codist/supervisor_adhoc.py` | 400 | 通用 400 | 400 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_authority.py` | 400 | 通用 400 | 400 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_brief.py` | 414 | 414 | 414 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_budget.py` | 396 | 通用 400 | 396 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_close_packet.py` | 60 | 通用 400 | 60 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_config.py` | 130 | 通用 400 | 130 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_converge.py` | 412 | 412 | 412 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_handover.py` | 380 | 通用 400 | 380 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_judge.py` | 706 | 706 | 706 | 0（只读） | 不改；写集必填校验前置在 `supervisor_dispatch_wiring.py`，避免触碰 706 锚点。 |
| `src/codist/supervisor_lease.py` | 397 | 通用 400 | 397 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_loop.py` | 400 | 通用 400 | 400 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_preview.py` | 400 | 通用 400 | 400 | 0（只读） | 本图不改。 |
| `src/codist/supervisor_queue.py` | 367 | 通用 400 | 367 | 0（只读） | 本图不改（严禁改队列 schema）。 |
| `src/codist/supervisor_reconcile.py` | 400 | 通用 400 | 400 | 0（只读） | 本图不改。 |

---

## 5. 自证命令与实际输出

### 5.1 `drawing check --stage list`

命令：
```powershell
$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m codist.drawing check dispatch/DRW-0059/DRW-0059.rev1.md --root . --stage list
```

退出码：`2`（仅剩 1 条预期 `E_PLACEHOLDER_MISSING`，其余零 finding）：
```text
E_PLACEHOLDER_MISSING /: DRW-0059 rev1 既没有占位（DRW-0059.rev1.placeholder.json）也没有评审记录（DRW-0059.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
```

### 5.2 `arch check`

命令：
```powershell
$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
```

首次实跑（20:53:28，并发 DRW-0056 尚未落盘 `review_transport.py`），退出码：`0`：
```text
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

末次复跑（20:57:52，并发 DRW-0056 已落盘 `src/codist/review_transport.py` 并修改 `src/codist/review_channel.py`，均属本图禁写集、本班未触碰），退出码：`2`：
```text
E_ARCH_MODULE_UNMAPPED /modules: src/codist/review_transport.py 未映射为 existing
E_ARCH_LAYER_IMPORT_INPUT review_channel → review_transport: src/codist/review_channel.py:10：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → channel_adapter: src/codist/review_transport.py:111：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → channel_probe: src/codist/review_transport.py:10：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → review_lenses: src/codist/review_transport.py:10：模块未在 ARCH 归层：review_transport
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

---

## 6. 回填与退役计划位置

位于 [DRW-0059.rev1.md](file:///F:/codist/dispatch/DRW-0059/DRW-0059.rev1.md) §「**回填与退役计划（R9）**」，明确规定：
1. 零历史事件回填（历史 `dispatch.ended`、`proposal.*` 与归档唤醒包保持 append-only 原样只读）；
2. `supervisor_wake._settle/_terminal` 无条件切换为 `supervisor_resume.fold_terminal_disposition`，历史未绑定终态天然保持 fail-closed 暂停，获准产生新 `dispatch_id` 后旧 `dispatch.ended` 永久退出消费路径；
3. 旧的无条件重放重复停机分支在 T02 同交付移除，**严禁**保留任何可切回旧行为或绕过裁决放行的开关，同步退役手工建包脚本依赖。

---

## 7. `git status --porcelain`

实跑输出：
```text
 M src/codist/review_channel.py
?? dispatch/DRW-0059/DRW-0059.rev1.md
?? dispatch/DRW-0059/author-report.md
?? drawings/DRW-0056.rev1.json
?? drawings/archive/DRW-0056.rev1.md
?? src/codist/review_transport.py
```

`git status --porcelain dispatch/DRW-0059`：
```text
?? dispatch/DRW-0059/DRW-0059.rev1.md
?? dispatch/DRW-0059/author-report.md
```

说明：本班仅新建 `dispatch/DRW-0059/DRW-0059.rev1.md` 与 `dispatch/DRW-0059/author-report.md` 两个文件；其余 4 项为并发 DRW-0056 施工在同工作树产生的变更，本班未触碰。
