# 独立评审 r2（DRW-0054 / T01）：5 条 P1 是否真的关闭

你是独立评审者，**只读**：不改文件、不写账本、**不跑整测试套件**（需要时可跑题面点名的单条 `unittest`）。

## 背景

上一轮你判 **暂不受理**，列了 5 条 P1（`dispatch/DRW-0054/T01/astra-r1.md`）。worker 已交 r2：`dispatch/DRW-0054/T01/report-r2.md`、控制台 `console-r2.log`。**图纸仍是注册的 rev1（`drawing_hash 13c1a256…`），本轮没有升版**——原因见文末「已知限制」，不要因此判不通过，但可以列 P2。

合同仍以 `prd/PRD-0001.md:2342`（REQ-190）与 `:6508`（AC-216）原文为准。改动只应落在：`src/codist/supervisor_wake.py`、`src/codist/supervisor_preview.py`、`src/codist/worker.py`、`src/codist/supervisor_judge.py`、`tests/test_m10_dispatch_wiring.py`。

## 只判三件事

### 一、五条 P1 逐条是否**真的**关闭（要机制，不要「看着对」）

对每一条，请指出**承载它的具体行**，并回答：**删掉/改坏哪一行会让哪条断言变红**？答不出来就是没关。

1. **P1-1 已派运行在 done 阶段失管**。现在 `_tick` 在**读清单与 `select_stage` 之前**先看 `supervisor_judge.resident_request(...)`（`supervisor_wake.py:146`）→ `_settle`；`_advance` 改用**派工当时的注册 pin** 取任务（`supervisor_wake.py:278-279`）。请核：
   - 它只认**常驻 actor 自己发起**的派工，不会替别的派工收口；
   - 任务已被受理后不再重放旧终态（`resident_request` 的 `task_state` / `completed` 判据）；
   - 收口仍经原 `_terminal → _advance`（未决信号、argue、repair、P2 handoff、闸门执行全部保留），**没有**直接写 `task.accepted`；
   - 它**不新增** `task.activated`、不授予新写权、不新派；
   - 对「重派后删清单」这一路，`done` 阶段仍能到 `task.accepted` 且只启动一次。
2. **P1-2 探针时序**。`supervisor_preview.validated_prepare` 现在按签名判断注入 `pre_probe`（`supervisor_preview.py:389-391`），`worker._prepare` 在选组与探针**之前**调用它（`worker.py:290,300-302`）。请核：
   - 真实的「guidance 在首次校验之后、探针之前变化」确实零 `channel_adapter.probe`、零启动；
   - CLI 不传 `pre_probe` 时行为与探针顺序不变；
   - 注入方式（`signature()` 里找 `pre_probe` 或 `VAR_KEYWORD`）不会把未知关键字塞进不接受它的 `prepare_fn`，也不会改变 `PreparedRun` 的 group 语义（`group=None` 之后才选组，失败路径是否仍报 `channel_deferred`）。
3. **P1-3 目标来源**。测试记录纯选择器返回的原对象并断言 identity 一路到 judge/包装器/真实 `worker.prepare`，并用 `route_fields` 的调用时序证明「命中显式重派时不取普通目标」。请核这个时序断言是否真的能抓住「`supervisor_wake.py:153` 改成始终取普通目标」和「发射前复制匹配行」两种改坏。
4. **P1-4 无候选原分流**。三个反例现在分别断言：缺行且 `done` → `tick()` 返回 `None` 且无唤醒包；错行且后继图生效 → `wake` + `E_SUPERVISOR_WAKE_INVALID` + reason 含 `active drawing does not match the verified next route`；匹配但版本漂移 → 本轮 `supervisor.wake.rejected` 的 `data.code == E_FIELD_OUT_OF_RANGE`。请核三种**没有被混成一种码**，且都重复 tick、监视 `service.start`。
5. **P1-5 结构化原码与严格排序**。`rejection_rows` 按**本 tick 日志偏移**解析 JSONL 的 `data.code` / `data.path`；新增不同键逆序输入。请核：把 `supervisor_judge.py:287` 的 `<=` 改成 `==` 会红；把 `data.code` 篡改成别的码（保留 `reason`）会红；`data.path` 也对得上。

### 二、这次重构有没有引入新问题（重点，不要只看 P1）

- `_tick` 顶部顺序变了：**唤醒包检查移到清单读取之前**（原来先读清单）。这是行为变化——请判它有没有破坏「唤醒期间不得因坏清单而误拒/误派」，以及 C-12 那类「清单坏 → 拒绝」在**没有**唤醒包时是否仍成立；
- `resident_request` 会挑「该图最后一条常驻派工」：如果最后一条常驻派工属于**另一个任务**（同图不同 task）或已 `blocked`/`skipped`，会不会收错口？
- `_advance` 用「派工时 pin」而不是「当前 facts」取任务：被 `amend` 过版本、或图在本轮被 `reopen` 时，会不会取到旧任务块却按新账本受理？
- `_settle` 现在会在**任何** stage 下处理终态（含失败终态）：失败终态在 done 阶段会不会从「静默」变成「每 tick 重复发唤醒包」？
- 新增的 `open_dispatch_signal`（原来私有 `_open_signal`）与原判据是否逐字等价；
- 行数硬顶：`supervisor_wake` 400/400、`supervisor_preview` 400/400、`worker` 458/477、`judge` 581/706，是否真的没超。

### 三、证据是否覆盖到「真跑」

`report-r2.md` 声称 C-01…C-12 与四组套件全 0。督导已独立复跑：115 项套件全绿；`tests.test_supervisor_wake` 仍是 2 failures + 1 error（K2 既有，见下）。请判新增的那几条测试是否真能跑出红/绿，而不是恒真断言（例如断言了「没有调用」但该路径本来就走不到）。

## 已知限制：**不许重复报**

1. `tests.test_supervisor_wake` 的 2 failures + 1 error 是既有夹具缺评审通道（backlog K2，reason 以 `review-model: effective review for worker (code), channels=[]` 打头），**非本轮引入**，不计阻塞。
2. `drawing audit DRW-0054` 的 5 条 `E_CREATED_COVERAGE` 指向 T02 尚未写的三个方法，属预期。
3. 本轮**没有升版**：`amend` 现在被那 5 条 `E_CREATED_COVERAGE` 挡住（`drawing check --stage full` 与 `amend` 共用同一套 full 检查），所以修法只能落在 rev1 内；新增的两条机制用例因此**不在图纸的 `steps` 里**，由督导在受理时单独执行并留证。这是已记账的偏差（`status.md`），不是隐瞒。
4. `tests/test_m10_dispatch_wiring.py` 已从 109 长到 216 行，超过图纸 D-04 声明的「≤110」；同上，待 T02 落地、`amend` 解锁后并回图纸。
5. 只验证离线接缝，未启动真实通道或常驻实例；`BLOCK_WORKER_DENYLIST` 仍不进接线负例码。

## 输出

P0 / P1 / P2 / P3（没有写「无」），每条给 `文件:行` + 复现要点 + 最小修法。**最后一句必须**是 **受理** 或 **暂不受理（列阻塞项）**。阻塞项只列 P0/P1。
