# R7：投影并成一条规则，四条判据补严

## 0. 本轮只做五件事

R6 评审给了五条发现：B01、A01、B02、B03、BR01。图纸已升到 rev3，写集多了投影底座与它的用例两个文件。上一轮落地的三处改造（结构化只读引用、去账本排他锁、错误域分离）保持不动，别回退。

## 1. B01：只投影当前任务（两处都要传）

- `PreviewService._render_preview` 与 `worker_prompt.project_drawing_tasks` 都加可选参数 `only_task: str | None = None`。
- 只过滤 `_render_preview` 不够：`project_drawing_tasks` 若照旧遍历全部任务，兄弟任务的 L1 超限或条目异常仍会连坐派发；必须一起过滤。
- 命令行整图预检保持 `only_task=None`（整图就是整图）；`validated_prepare` 传 `only_task=task1`。
- 整图加载、注册哈希与需求/架构 pin 核验照旧，不许因为只要一个任务就省掉。
- 用例：`test_first_attempt_not_blocked` 里让兄弟任务 T02 的引导文件损坏，断言 T01 照常派发；同一夹具下命令行整图预检仍退出 2。

## 2. A01：投影只留一份（唯一权威在 ledger_view 的 tier 投影）

- 参数不是任务号，是 `target_override: tuple[dict, Mapping[str, Any], str] | None = None`：载入注册块与任务号一起传。离线预检时账本里没有激活事件，只给任务号取不到。
- `target_override` 非空时：`drawing` 用注册块里的 `{"id": 图纸号, "rev": 版本}` 构造，`task` 取第三项；`states[task]` 必须改成 `states.get(task, "current")`（缺省分支下行为逐字节不变，未激活任务按 `current`，已 `blocked`/`repairing` 的保留真实状态）。
- 历史里程碑缓存改按键值三元组命中当前块，不再用对象相等比较。
- 删掉 `worker_prompt.compact_l1` 与那套重复组装；`project_drawing_tasks` 逐任务调 `ledger_view._project_tier(root, 1, …)` 与 `tier=2`，保留 `len(l1) > L1_MAX_BYTES` 时报 `/l1` 的行为。
- 异常映射必须逐条还原，否则两个老用例必红：注册块读不出 → `/drawings/DRW-xxxx.revN` + `input_error`；债务文件权限错 → `/reviews/REVIEW-DEBT.json` + `system_error`；`OSError` 仍走 `authority_io_err`。
- `worker._prepare` 仍走 `ledger_view.build_tier`，那条路的既有断言不许改。
- 行数：`ledger_view` ≤400（现在 397，改动后应落 393 左右，省的行从它自身冗余里挤）；`worker_prompt` 必须净减（约 357）；`supervisor_preview` ≤240 且 0 行超 200 字符；`worker` 保持 386。

## 3. B02：拿不到提示词就拒收

- `validated_prepare` 里 `if isinstance(prompt, str):` 改成「不是字符串或为空 → 拒收」，报 `E_FIELD_OUT_OF_RANGE` + `business_reject`（沿用现有错误域，不新增码）。
- 补三条反例：`prompt=None`、`prompt` 是 bytes、返回对象没有该属性；三条都必须落在拒绝分支。

## 4. B03：并发用例必须留成功回执（只改测试）

- 不许改 `ledger_store`。Windows 上 `HEAD.json` 原子替换与无锁读会偶发 `PermissionError`，允许短退避重试，但每次尝试用唯一 `note_id`（`append` 是先写段再换头，重试可能已经落账）。
- 只把 `append` 正常返回的事件记入成功回执，结束断言：`errors` 为空、回执条数等于预期、每条回执的 `(seq, hash, id)` 都能在 `store.verify()` 与 `load_verified_events` 里看到。
- 反向判据：写方全失败时这个用例必须红。

## 5. BR01：只清理自己建的临时文件

- 以排他创建成功为唯一依据：`created` 布尔随创建成功置真，改名成功后置假，清理时只有真才删。
- 别把排他打开挪到 `try` 外面：那段 `try` 还负责把 `OSError` 转成系统错误分类，挪出去会让 POSIX 上直接裸抛。
- 补单测：预存同名临时文件后触发创建失败，断言返回内部错误且预存文件字节完好。

## 6. 必跑

- 图纸五个步骤逐条复跑，首个红、其余四个绿。
- `tests.test_supervisor_preview`、`tests.test_ledger_view`、`tests.test_worker_entry`、`tests.test_worker_contract`、两个冻结能力用例、`codist.arch check`。
- 行数自检：报 `ledger_view`、`worker_prompt`、`worker`、`supervisor_preview` 四份的行数与超 200 字符行数。
- 真实指导自检：用落地后的校验器跑一遍本文件，报字节数与退出码。

## 7. 边界

- 写集：`src/codist/supervisor_preview.py`、`src/codist/worker_prompt.py`、`src/codist/worker.py`、`src/codist/ledger_view.py`、`tests/test_supervisor_preview.py`、`tests/test_ledger_view.py`、`docs/capability-baseline.json`、`tests/test_capability_claim_binding.py`、`tests/test_code_capability_trace.py`。其余一律不碰。
- 不许把 `ledger_view` 塞进本模块清单：那是别的图纸的所有权，会撞重复属主。
- 不动图纸与账本，不改 `src/codist/ledger_store.py`（已到 499 行上限），不调上限，不删既有用例换绿。

## 只读引用

- drawings/DRW-0028.md
- reviews/D-5096ab1da0c64471b8b7c3cf8cd795aa.json
- run/investigations/T01-R6-INV/result.md
