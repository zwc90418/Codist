全部诊断在只读状态下完成（未改任何文件、未跑任何写盘命令）。先给核心判断，再按你要求的五节输出。

**核心判断（Q1–Q5 要点速览）**：
- **Q1（A01）**：你的候选方案在 **ARCH 层间边、R2 无环、既有夹具与 `≤400` 行预算**上**全部成立**（先纠偏一处事实：[ARCH-0001.md](file:///F:/codist/arch/ARCH-0001.md#L2497-L2501) rev46 里 `ledger_view` 实际是 `service` 层而非 `io` 层，`ledger_store` 才是 `io`；同层 `service -> service` 合法，且 [worker_prompt.py](file:///F:/codist/src/codist/worker_prompt.py#L11) 本就已导入 `ledger_view`）。但有两处细节必须补齐：
  1. **参数不能只传 `task_id`**：开工前离线 `preview`（`activate=False`）时账本尚无 `drawing.activated` / `task.activated`，`_drawing(events)` 返回 `drawing=None`；参数须为 `target_override: tuple[dict, Mapping[str, Any], str] | None = None`（传 `(registration_dict, block, tid)`），且 [ledger_view.py](file:///F:/codist/src/codist/ledger_view.py#L344) 的 `states[task]` 须改为 `states.get(task, "current")`（默认 `None` 分支下 `task` 必在 `states` 内，行为零变化；`target_override` 下未激活任务取 `"current"`，已 `blocked`/`repairing` 任务保留真实状态，保住 `test_f07`）。
  2. **写集门禁（必看）**：[DRW-0028.md](file:///F:/codist/drawings/DRW-0028.md#L665-L690) rev2 的 `T01.declarations.modified` **未包含** `src/codist/ledger_view.py`。不动 `ledger_view.py` 无法消掉 A01（见第 4 节证明）；直接改它会被 [code_bundle.py](file:///F:/codist/src/codist/code_bundle.py#L110) + [review_report.py](file:///F:/codist/src/codist/review_report.py#L285-L298) 判 `undeclared`（`E_REVIEW_BLAST_UNREPORTED` / `BREAK_UNDECLARED_FILE`）。因此督导派工前须做一次**不碰 ARCH、不碰 `scope`、不碰 `architecture.modules`** 的轻量 `codist.drawing amend drawings/DRW-0028.md --reason repair --of 2`（升 rev3，仅往 `T01.declarations.modified` 加一条 `src/codist/ledger_view.py`），并补 `drawing.activated`（`rev=3`）。
- **Q2（B01）**：CLI 入口链路为 [supervisor.py](file:///F:/codist/src/codist/supervisor.py#L232) `SupervisorPreviewCli.run` → [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L192) `PreviewService.preview_drawing` → `_render_preview`（`only_task=None`，保留整图检查）。但**不能只在 `_render_preview` 过滤**——R6 B01 明确要求“派工比对**只投影**、读取并校验当前任务”，Break 透镜也点了整图物化；必须把 `only_task: str | None = None` 同时传进 `_render_preview` 与 `worker_prompt.project_drawing_tasks`，在 `validated_prepare` 传 `only_task=task1`。
- **Q3（B02）**：在 [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L230-L235) `validated_prepare`（`service` 层）把 `if isinstance(prompt, str):` 改为 `if not isinstance(prompt, str) or not prompt: raise _err("/prompt", "prepared dispatch must provide a text prompt")`，抛 `PreviewError`（`code="E_FIELD_OUT_OF_RANGE"`, `kind="business_reject"`）。这与 [DRW-0028.md](file:///F:/codist/drawings/DRW-0028.md#L429-L442) `W-07` 的 `error_code: "E_FIELD_OUT_OF_RANGE"` 完全一致（不能造新错误码，否则破 `codes.py` 闭集门）；既有 `test_f04` 的 `race_prepare` 在 L229 先命中 pin 漂移，不受影响。
- **Q4（B03）**：**纯改测试、零生产代码改动**。Windows 偶发 `PermissionError` 的根因是 [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L345-L352) `Ledger.append` 写完 `current.jsonl` 后用 `os.replace` 刷 `HEAD.json` 时撞上无锁读线程打开 `HEAD.json`（注：`ledger_store.py` 499/499 行且不在写集，严禁动生产代码）。测试里对单条 `append` 的瞬态 `PermissionError` 做短退避重试（每次尝试用唯一 `note_id`，直到拿到返回的 `event` 回执；耗尽重试则抛错入 `errors`），最后核对全部成功回执的 `(seq, hash, note_id)` 均出现在 `store.verify()` 与 `ledger_query.load_verified_events` 中。
- **Q5（BR01）**：在 [worker_prompt.py](file:///F:/codist/src/codist/worker_prompt.py#L160-L181) `write_replace_pinned` 以排他打开（POSIX `os.open(..., O_CREAT|O_EXCL)` / Windows `_win_open(..., disp=1)` 即 `CREATE_NEW`）**成功返回 `fd`** 作为唯一判据置 `created = True`，并在 `_rotate_file` 成功后置 `created = False`；`except BaseException:` 仅当 `created` 为真时 `unlink`（保留 `try` 内 `OSError -> authority_io_err` 包装，不把 `os.open` 移出 `try` 以免 POSIX 裸抛 `OSError`）。全文件及 `supervisor_preview.py` 内无其它 `unlink` 清理点。

---

### 1. 结论表

| finding | 落点(文件:函数) | 修法 | 净行数变化 | 会红的测试 |
|---|---|---|---|---|
| **B01** (P1) | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L173-L176) `PreviewService._render_preview`、`validated_prepare`；[worker_prompt.py](file:///F:/codist/src/codist/worker_prompt.py#L320-L367) `project_drawing_tasks` | `_render_preview` 与 `project_drawing_tasks` 同加 `only_task: str \| None = None`；CLI `preview_drawing` 默认 `None` 查整图，`validated_prepare` 传 `only_task=task1` 只投影/读/验当前任务（保留 `_load_registered_drawing` 整图哈希与 pin 核验） | `supervisor_preview.py`: `0`（与 A01 合并计入 `worker_prompt.py`） | 默认值兼容，既有测试 **0 红**；须在 `Preview.test_first_attempt_not_blocked` 补“兄弟任务 T02 指导损坏时 T01 照常派发、CLI `preview` 仍退 2”的负控断言 |
| **A01** (P2) | [ledger_view.py](file:///F:/codist/src/codist/ledger_view.py#L295-L366) `_project_tier`；[worker_prompt.py](file:///F:/codist/src/codist/worker_prompt.py#L307-L367) `compact_l1` + `project_drawing_tasks`；[supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L17) | `_project_tier` 加 `target_override: tuple[dict, Mapping[str, Any], str] \| None = None` 且 `states.get(task, "current")`；删 `worker_prompt.compact_l1` 与重复组装，`project_drawing_tasks` 逐任务调 `_project_tier(tier=1/2)` 并映射 `ViewInputError`/`OSError`/`ValueError` 与 `L1_MAX_BYTES`；删 `supervisor_preview` 未用 `_compact_l1` 导入 | `ledger_view.py`: `-4`；`worker_prompt.py`: `-33`；`supervisor_preview.py`: `0` | 若漏映射异常路径，会红 `Preview.test_f07_projection_folds_full_task_and_governance_truth`（`/drawings/DRW-0000.rev1`）与 `Preview.test_n03_unreadable_input_surfaces_system_error`（`REVIEW-DEBT.json` 权限错退 3）；按下方映射实现则 **0 红**（且 `test_worker_entry` 钉住的 `build_tier` 调用保持全绿） |
| **B02** (P2) | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L230-L235) `validated_prepare` | 把 `if isinstance(prompt, str):` 改为 `if not isinstance(prompt, str) or not prompt: raise _err("/prompt", ...)`（抛 `PreviewError` / `E_FIELD_OUT_OF_RANGE`），反缩进下方 3 行比对逻辑 | `supervisor_preview.py`: `0` | 既有测试 **0 红**（`test_f04` 的 `race_prepare` 在 L229 先触发 `/drawing` 漂移拒绝）；在 `Preview.test_prompt_source_divergence_rejected` 补 `prompt=None`、`prompt=b"..."`、无 `prompt` 属性对象及 `WakeService.tick` 拒派不断账用例 |
| **B03** (P2) | [tests/test_supervisor_preview.py](file:///F:/codist/tests/test_supervisor_preview.py#L1430-L1464) `Preview.test_n02_no_ledger_lock_and_no_post_commit_rollback` | 仅改测试：`writer` 对 Windows `HEAD.json` `os.replace` 瞬态 `PermissionError` 做有限退避重试（每次尝试唯一 `note_id`），收集 `store.append` 返回的 `event` 回执（`len == 15`），结束后用 `store.verify()` 与 `ledger_query.load_verified_events` 核对全部回执 `(seq, hash, note_id)` 可见且读线程与写线程真实交叠 | 生产代码 `0`；测试约 `+14` | 仅改 `test_n02` 自身（原测试吞掉全部写失败仍绿，改后若写全部失败或链不一致必红） |
| **BR01** (P2) | [worker_prompt.py](file:///F:/codist/src/codist/worker_prompt.py#L160-L181) `write_replace_pinned` | 置 `created = False`；仅在排他创建 `fd` 返回后置 `created = True`、`_rotate_file` 成功后置 `created = False`；`except BaseException:` 仅 `if created:` 执行 `unlink`，保留异常转译为 `PromptIOError` | `worker_prompt.py`: `+3` | 既有测试 **0 红**；新增排他创建碰撞单测（固定临时名预先落盘，断言抛 `E_INTERNAL` 且预存文件字节完好未删，写阶段失败仍清理自建 `.tmp`） |

---

### 2. A01（含同轮改动）行数收支明细

关于 Q1(c) 的替代方案对比：若在 `ledger_view.py` 另拆内层 `_assemble_tier` 供两边调，`ledger_view.py` 反倒要多花函数签名行（逼近 399/400），且 `worker_prompt.py` 仍残留 `ms_for`/`resume_hints`/`_debt_waivers` 半套准备逻辑，容易再被 R3 挑“半套重复”；反过来让 `ledger_view` 调 `worker_prompt` 会与既有 `worker_prompt -> ledger_view` 形成 R2 环依赖。**给 `ledger_view._project_tier` 加 `target_override` 就是最省行、R3 最干净的唯一解。**

#### A. [src/codist/ledger_view.py](file:///F:/codist/src/codist/ledger_view.py#L295-L366)（现 **397** 行）
- `L295-L296`（`0` 行）：`_project_tier` 签名末尾加 `target_override: tuple[dict, Mapping[str, Any], str] | None = None`（单行 148 字符）。
- `L297-L300`（`-2` 行）：两条 `if tier == 3:` / `if tier == 4:` 合并为两行单行早退。
- `L301-L305`（`+4` 行，5 行 → 9 行）：保留 `_drawing(events)` 取 `task_fact_drawings, valid_activations`；`target_override` 非空时解包 `registration, contract, _` 并构造 `drawing = {"id": registration["drawing_id"], "rev": registration["revision"]}`，否则走原 `_registered_contract`；`_task_snapshot` 返回 `selected, states, blocks, recovered`，令 `task = target_override[2] if target_override is not None else selected`。
- `L311-L315`（`-3` 行，5 行 → 2 行）：`pins` 合并为两行字典并集表达式。
- `L319`（`-1` 行）：删函数内多余空行。
- `L323`（`0` 行）：`pinned == registration` 改为 `(registration.get("drawing_id"), registration.get("revision"), registration.get("drawing_hash")) == key`（189 字符 ≤ 200）。
- `L341-L343`（`-2` 行，3 行 → 1 行）：`block_codes = set(blocks.values()) | ({failure["blocked_code"]} if failure and failure["blocked_code"] else set())`。
- `L344`（`0` 行）：`states[task]` → `states.get(task, "current")`。
- **小计**：`397 + (0 - 2 + 4 - 3 - 1 + 0 - 2 + 0) =` **393 行**（距 400 行硬门留 **7 行余量**，最长行 ≤ 189 字符）。

#### B. [src/codist/worker_prompt.py](file:///F:/codist/src/codist/worker_prompt.py#L160-L368)（现 **387** 行）
- `L11`（`0` 行）：从 `from . import (...)` 移除不再使用的 `agents_config, deferred_resume`。
- `L160-L181`（`+3` 行，BR01）：`created = False` / `created = True` / `_rotate_file` 后 `created = False` / `if created:` 保护 `unlink`。
- `L307-L319`（`-13` 行）：整段删除 `compact_l1`（含尾空行）。
- `L320-L367`（`-20` 行，48 行 → 28 行）：`project_drawing_tasks` 增加 `only_task: str | None = None`，校验任务列表后逐任务调用 `ledger_view._project_tier(root, 1, ..., target_override=(reg, block, tid))` 与 `tier=2`，保留 `len(l1) > ledger_view.L1_MAX_BYTES` 报 `io_err("/l1", ...)`，并将 `ViewInputError` / `OSError` / `(ValueError, KeyError, TypeError, RecursionError)` 映射为既有 `PromptIOError` 路径（匹配 `(DRW-\d+)\s+rev(\d+)` → `/drawings/DRW-xxxx.revN`、`REVIEW-DEBT` → `/reviews/REVIEW-DEBT.json`）。
- **小计**：`387 + (3 - 13 - 20) =` **357 行**（距 400 行留 **43 行余量**，0 行 > 200 字符）。

#### C. [src/codist/supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L14-L240)（现 **240** 行）
- `L17`（`0` 行）：删未使用的 `compact_l1 as _compact_l1,`。
- `L173-L176`（`0` 行，B01）：`_render_preview` 增加 `only_task: str | None = None` 并透传给 `worker_prompt.project_drawing_tasks(..., only_task=only_task)`（最长行 163 字符）。
- `L231-L235`（`0` 行，B01 + B02）：`if isinstance(prompt, str):` 替换为 `if not isinstance(prompt, str) or not prompt: raise _err("/prompt", "prepared dispatch must provide a text prompt")`，反缩进下方 3 行并在 `_render_preview` 传 `only_task=task1`（最长行 161 字符）。
- **小计**：`240 + 0 =` **240 行**（守住 `≤ 240` 行自设上限，0 行 > 200 字符；T02 仍保有 ≥160 行空间）。
- 附：[src/codist/worker.py](file:///F:/codist/src/codist/worker.py) **0 改动，保持 386 行**。

---

### 3. 如果我是你，这一轮会怎么下指导

> **督导前置动作（派工前必做，否则 worker 改 `ledger_view.py` 必撞未声明写集门）**：
> 1. 将 `drawings/DRW-0028.md` 从 `rev2` 升 `rev3`：不动 `ARCH-0001` rev46、不动 `scope`、**不往 `architecture.modules` 加 `ledger_view`**（防与 `DRW-0026` 撞 `E_OWNER_DUPLICATE`），仅在 `T01.declarations.modified` 追加 `{"path": "src/codist/ledger_view.py", "reason": "T01 为 _project_tier 增加单任务 target_override，消除 worker_prompt 重复投影与 L1 压缩（A01）"}`，刷新 `confirmation.drawing_hash` 后执行 `py -X utf8 -m codist.drawing amend drawings/DRW-0028.md --reason repair --of 2`。
> 2. 按仓规补图级与任务级激活：`drawing.activated`（`DRW-0028` `rev=3`）+ `task.activated`（`DRW-0028/T01` `rev=3`），再写 `dispatch/DRW-0028/T01/task_guidance.md`。

可直接拷入派工指导 / prompt 的硬性要求如下（已避开宿主 Goal 触发句式）：

```markdown
本班职责：在 DRW-0028 rev3 授权写集内一次性闭合 R6 全部五条发现（B01 / A01 / B02 / B03 / BR01），不触碰禁写集与写集外文件。

## 硬性实现要求

1. **A01（投影与 L1 压缩同源，`ledger_view.py` + `worker_prompt.py`）**
   - 在 `src/codist/ledger_view.py` 的 `_project_tier` 增加关键字参数 `target_override: tuple[dict, Mapping[str, Any], str] | None = None`（默认 `None` 时行为逐字节不变）。
   - `target_override` 非空时解包 `(registration, contract, override_task)`，构造 `drawing = {"id": registration["drawing_id"], "rev": registration["revision"]}`，仍跑 `_drawing(events)` 与 `_task_snapshot(...)` 获取 `task_fact_drawings / valid_activations / states / blocks / recovered`，但令 `task = override_task`；L323 历史里程碑缓存按 `(registration.get("drawing_id"), registration.get("revision"), registration.get("drawing_hash")) == key` 命中当前块；L344 将 `states[task]` 改为 `states.get(task, "current")`。
   - 删除 `src/codist/worker_prompt.py` 的 `compact_l1` 及重复组装逻辑（移除未用导入 `agents_config`、`deferred_resume`，同步删除 `supervisor_preview.py` 未使用的 `_compact_l1` 导入）；`project_drawing_tasks` 改为逐任务调用 `ledger_view._project_tier(root, 1, ...)` 与 `tier=2`，保留 `len(l1) > ledger_view.L1_MAX_BYTES` 抛 `io_err("/l1", ...)`，并将 `ViewInputError` 映射为 `/reviews/REVIEW-DEBT.json`、`OSError` 经 `authority_io_err` 映射（含 `REVIEW-DEBT` 路径归属）、`(ValueError, KeyError, TypeError, RecursionError)` 映射为 `input_error`（匹配 `(DRW-\d+)\s+rev(\d+)` 时 path 取 `/drawings/DRW-xxxx.revN`）。

2. **B01（派工比对只投影/读取/校验当前任务，`supervisor_preview.py` + `worker_prompt.py`）**
   - `PreviewService._render_preview` 与 `worker_prompt.project_drawing_tasks` 均增加 `only_task: str | None = None`。
   - `PreviewService.preview_drawing`（CLI `supervisor preview` 入口）保持 `only_task=None` 检查整图所有任务；`validated_prepare` 调用 `_render_preview(..., only_task=task1)`，只投影、读取并校验 `task1`（保留 `_load_registered_drawing` 整图哈希与 PRD/ARCH pin 校验）。
   - 在 `Preview.test_first_attempt_not_blocked` 补负控断言：令兄弟任务 `T02` 的 `task_guidance.md` 写入非法内容（如空文件或契约覆盖文本），证明 `WakeService.tick` 仍正常派发 `T01`，而 CLI `supervisor preview --drawing DRW-0001` 仍退出 2（`E_FIELD_OUT_OF_RANGE`）。

3. **B02（生产者缺文本 prompt 硬拒收，`supervisor_preview.py`）**
   - 在 `validated_prepare` 中将 `if isinstance(prompt, str):` 改为 `if not isinstance(prompt, str) or not prompt: raise _err("/prompt", "prepared dispatch must provide a text prompt")`（抛 `PreviewError` / `E_FIELD_OUT_OF_RANGE`），不得跳过比对返回成功。
   - 在 `Preview.test_prompt_source_divergence_rejected` 补齐 `prompt=None`、`prompt=b"..."`、返回对象无 `prompt` 属性三类负例，并接真实 `WakeService.tick` 证明不启动派工且不落 `dispatch.requested`。

4. **B03（并发无锁预览测试闭环，仅改 `tests/test_supervisor_preview.py`）**
   - 严禁修改 `src/codist/ledger_store.py`。在 `Preview.test_n02_no_ledger_lock_and_no_post_commit_rollback` 中，写线程用事件与读线程对齐确保真实并发交叠；对 Windows `HEAD.json` 原子替换偶发的瞬态 `PermissionError` 做短退避重试（每次尝试使用唯一 `note_id`，耗尽重试则记入 `errors`），记录全部 15 条 `store.append` 返回的成功事件回执，并在结束后通过 `self.store.verify()` 与 `ledger_query.load_verified_events` 断言 `errors == []`、15 条回执的 `(seq, hash, note_id)` 全部在最终链上可见。

5. **BR01（排他创建确认后才允许异常清理，`worker_prompt.py`）**
   - 在 `write_replace_pinned` 中增设 `created = False`：仅当排他创建（`_win_open(..., disp=1)` 或 `os.open(..., O_CREAT | O_EXCL)`）成功返回 `fd` 后置 `created = True`，`_rotate_file` 成功后置 `created = False`；`except BaseException:` 仅在 `created` 为真时 `unlink` 临时文件，且保持 `OSError -> authority_io_err` 的错误分类不变。补排他碰撞单测证明预存同名文件绝不被误删。

6. **行数与长行硬门（提交前必跑）**
   - `ledger_view.py ≤ 395` 行、`worker_prompt.py ≤ 365` 行、`worker.py ≤ 386` 行、`supervisor_preview.py ≤ 240` 行；四个文件均不得出现 `> 200` 字符长行。

## 必跑验收命令

py -X utf8 -c "import pathlib; limits={'src/codist/supervisor_preview.py':240,'src/codist/worker_prompt.py':400,'src/codist/ledger_view.py':400,'src/codist/worker.py':400,'src/codist/supervisor.py':400}; [(_ for _ in ()).throw(AssertionError(f'{p}: lines={len(ls)} max_col={ max(map(len,ls)) }')) for p,lim in limits.items() for ls in [pathlib.Path(p).read_text('utf-8').splitlines()] if len(ls)>lim or max(map(len,ls),default=0)>200]; print('LINE_GATES_OK')"
py -X utf8 -m codist.arch check --arch arch/ARCH-0001.md
py -X utf8 -m unittest tests.test_supervisor_preview tests.test_ledger_view tests.test_worker_entry tests.test_worker_contract tests.test_capability_claim_binding tests.test_code_capability_trace
```

---

### 4. 不同意评审的地方（契约边界冲突与证据）

五条发现的技术问题本身全部属实，**唯一与当前 rev2 边界冲突的是 A01 的落点要求**：

- **冲突点**：R6 `A01` 要求“让 `worker_prompt.project_drawing_tasks` 与 `ledger_view._project_tier` 复用同一套 L1/L2 组装与压缩规则，仅让预览路径指定待投影任务”，但在当前已注册的 [DRW-0028.md](file:///F:/codist/drawings/DRW-0028.md#L665-L690)（rev2）中，`src/codist/ledger_view.py` **不在** `T01.declarations.modified` 写集里。
- **为什么不改 `ledger_view.py` 就不可能干净消除 A01（Q1d 证明）**：
  1. [test_worker_entry.py](file:///F:/codist/tests/test_worker_entry.py#L210-L216) 用 `patch.object(ledger_view, "build_tier", wraps=ledger_view.build_tier)` 硬断言 `worker.run` 必须走 `ledger_view.build_tier(root, 1/2)` → `ledger_view._project_tier`。
  2. [ledger_view.py](file:///F:/codist/src/codist/ledger_view.py#L301-L366) 的 `_project_tier` 将“从账本取当前激活图/激活任务”（L301–L304）与“单任务 L1/L2 组装 + L1 三段降级压缩”（L328–L366，共 **39 行不可压缩的规则本体**）写死在同一个闭包内。
  3. 离线 `preview` 在未激活图纸上（`activate=False`）没有 `drawing.activated` / `task.activated` 事件；若在 `worker_prompt` 侧伪造合成激活事件喂给 `_project_tier`，[ledger_view.py](file:///F:/codist/src/codist/ledger_view.py#L117-L120) 处理 `task.activated` 时会把既有的 `"blocked"` / `"repairing"` 状态覆写成 `"current"` 并执行 `blocks.pop(task_id, None)` 抹掉阻塞码，直接打红 `Preview.test_f07`（L1022–L1034）。
  4. 因此，worker 在 rev2 下既无权改 `ledger_view.py`（改了必触发 `code_bundle.py:110` `undeclared` → `review_report.py:293` `E_REVIEW_BLAST_UNREPORTED`），又无法在不改 `ledger_view.py` 的前提下复用那 39 行组装/压缩逻辑。
- **最小可行替代边界**：不触碰任何禁区（不升 `ARCH-0001`、不加 ARCH 模块、不改 `DRW-0028.scope`），由督导在派工前做一次 `drawing amend --reason repair --of 2` 把 `src/codist/ledger_view.py` 加入 `T01.declarations.modified`（升 rev3）。[drawing_schema.py](file:///F:/codist/src/codist/drawing_schema.py#L791-L836) 的 `accepted_freeze` 只冻结 `traces` / `assertions` / `done_when.evidence`，完全允许 `repair` amend 扩 `T01.declarations.modified`（rev1→rev2 已用同一路径验证过）。

---

### 5. 风险：这一轮最可能再次踩空的点

1. **漏做 `DRW-0028` rev3 `amend` 或漏补 `drawing.activated`（必停机风险）**
   - 若直接让 worker 改 `ledger_view.py` 而未升 rev3，`codist.review run` 会报未声明改动；若升了 rev3 但忘了补 `drawing.activated`（`rev=3`），督导首个 tick 就会按仓规实测那样报 `E_SUPERVISOR_WAKE_INVALID: active drawing does not match the verified next route` 停机。同时切记**不要**把 `ledger_view` 塞进 `DRW-0028.architecture.modules`，否则与 `DRW-0026` 撞 [ownership.py](file:///F:/codist/src/codist/ownership.py#L1124-L1128) 的 `E_OWNER_DUPLICATE`。
2. **`_project_tier` 的 `states[task]` KeyError 与异常分类退化**
   - 未激活图纸离线 `preview` 时 `states` 为空字典 `{}`，[ledger_view.py](file:///F:/codist/src/codist/ledger_view.py#L344) 原写的 `states[task]` 会直接抛 `KeyError`（在 `project_drawing_tasks` 若被兜成 `input_error` 会让所有未激活图 `preview` 全红！）；必须改成 `states.get(task, "current")`。同时 `_project_tier` 内部抛的 `ValueError("cannot verify registered drawing DRW-0000 rev1")` 与 `REVIEW-DEBT.json` 的 `PermissionError` 必须在 `project_drawing_tasks` 精确还原成原 `path` 与 `kind`，否则 `test_f07` 与 `test_n03` 必红。
3. **B01 只在 `_render_preview` 过滤而没传进 `project_drawing_tasks`**
   - 若 `project_drawing_tasks` 仍遍历 `block["tasks"]` 全量投影，一旦兄弟任务 `T02` 的 L1 超 1024 字节或条目异常，派发 `T01` 仍会被 `T02` 连坐拦停，且评审复查 B01（“派工比对只投影、读取并校验当前任务”）会再次判未修透。
4. **B03 重试复用同一 `note_id` 导致重复落账误判**
   - [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L345-L352) `Ledger.append` 是**先写 `current.jsonl` 并 `fsync`、再 `os.replace(HEAD.json)`**。Windows 上 `_write_head` 抛 `PermissionError` 时，该条事件其实已经进 `current.jsonl`（下一次 `append` 调 `last(locked=True)` 会自动自愈 `HEAD.json`）。因此测试重试时每次尝试用 `f"N-conc-{i}-{attempt}"`，只把 `append` 正常返回的 `ev` 记入成功回执列表，再核对回执集合是最终 `verified_events` 的子集且 `len(receipts) == 15`，既严谨又不会因自愈多出一条旧尝试而误判。
5. **BR01 把 `os.open` 移出 `try` 导致 POSIX 裸漏 `OSError`**
   - 不要照搬 `supervisor_loop._write_atomic_pinned` 直接把 `fd = os.open(...)` 提到 `try` 外——`write_replace_pinned` 的 `try` 块还承担把 `OSError` 转译为 `PromptIOError("E_INTERNAL", kind="system_error")` 的职责。用 `created = False` 布尔位留在 `try` 内，才能同时保住“不误删他人预存文件”和“POSIX/Windows 错误分类一致”。

```json
{"request_hash":"cc0116d47587a95e299d28ce645b3b41e39e789bf287c40929490b0c7d16bf7f","state":"succeeded"}
```
{"request_hash":"cc0116d47587a95e299d28ce645b3b41e39e789bf287c40929490b0c7d16bf7f","state":"succeeded"}
