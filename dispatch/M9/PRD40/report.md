STATUS: done

# M9-PRD40 施工报告（PRD rev39 → rev40）

## 1. 结论摘要

已按 `dispatch/M9/REVIEW-PRD39/astra-r1.md`（22 条 findings：P0=5 / P1=16 / P2=1）与 `dispatch/M9/REVIEW-PRD39/VERDICT.md` 裁定，完成 `prd/PRD-0001.md` 升版至 **rev40**：

- `revision`: `39 → 40`，版本记录区首行已按合同原文追加 rev40 说明。
- `REQ-172…REQ-181`（10 条）与 `AC-198…AC-207`（10 条，共 44 条 case）已逐条修完全部 **5 条 P0 + 16 条 P1**；编号与既有 171 条 REQ / 197 条 AC / 全部顶层声明字段（`schema`/`prd_id`/`title`/`goal`/`out_of_scope`/`undecided`/`constraints`/`glossary`/`confirmation`）**逐项零改动**。
- `rev 40 reqs 181 acs 207`；最长 `statement` = **`300`**（全部 ≤300）；`AC-198…AC-207` 每条 `criterion` 的 `cN` 与 `verify.cases` 的 `id` 集合 **100% 一一对应**（`ALL_BIJECTIVE: True`）；`codist.sources check --prd prd/PRD-0001.md` 退出 **`0`**。
- **P2 备忘**（未改动 `reqdiscuss/`）：`#13` 的理由需督导另行在 coverage.json 改成逐项承接（claims 迁移/模块抽离/基线重冻由 OPS-LOG §36 与 ARCH rev33 承接）。

## 2. P0-1 选型说明（选 `(b)` 及代码依据）

- **选型**：**选 `(b)`**。
- **代码依据**：
  1. `src/codist/ledger_shapes.py:230-242` 中 `dispatch.ended` 的闭集字段为必填 `dispatch_id / outcome / exit_code / error_class / excerpt / tier / blocked_code` 与可选 `review / receipt / task_id`，且 `violations()` 对未登记键一律拒收（无 `counts_toward_backoff` 之类布尔字段）；`DISPATCH_OUTCOMES`（第 368 行）当前闭集为 `{"returned", "timeout", "error"}`。
  2. `src/codist/ledger_view.py:170-198,356` 的 `_dispatches()` 将所有 `dispatch.ended` 统一计入 `attempts = len(finished)`，并将任意 `outcome != "returned"` 视为失败；`src/codist/flow_model.py` 与 `src/codist/closure_model.py` 不承担 `dispatch.ended` attempts/退避 fold。
- **落点**：不改写 `REQ-08` 正文；在 `REQ-172` 中显式写明无信封且子进程已死时补 `dispatch.ended{outcome:"supervisor_interrupted"}`（沿用同一事件既有字段、扩展 `outcome` 枚举），并与 `REQ-08` 并存：**fold 新增分支仅结清在途，不计 `attempts` 与连续失败退避**；同时在 `AC-198 c3` 中明确验收该 fold 分支与历史 `REQ-08` 回放不变。

## 3. 五条 P0 修正对照表

| # | 位置 | 修正落点 |
|---|---|---|
| P0-1 | `REQ-172` / `AC-198 c3` | 选 `(b)`：补 `dispatch.ended{outcome:"supervisor_interrupted"}`（既有字段），显式引用 `REQ-08` 说明共存——fold 新增分支仅结清在途，不计 `attempts` 与连续失败退避；`REQ-08` 正文一字未动。 |
| P0-2 | `REQ-174` / `AC-200 c1` | 改为「一个 tick 内识别 `.done.json` 并推进首个合法动作，验收与派工分 tick 依序，全程 0 次 Agent 督导调用」，消除与 `REQ-08`/`AC-13` 冲突；case 方法名同步更新。 |
| P0-3 | `REQ-174` / `AC-200 c1` | 改为「复用轮内既有 `@2` 报告，沿 `completed→reviewing→accepted` 推进（仅免新增评审调用，不免 `REQ-142` 状态链）」；`AC-200 c1` 断言事件序列含 `reviewing` 且无新的 `review.requested`。 |
| P0-4 | `REQ-178` / `AC-204 c5` | 加显式例外句：「按 `REQ-38` 执笔已授权 `repair` 改图为唯一例外，受冻结字段、改图预算与 `capability_ref` 约束」；`AC-204 c5` 同步验收放行边界及冻结字段/预算拒收。 |
| P0-5 | `REQ-178` / `AC-204 c1,c5` | 改为「PRD 代签校验器只核授权串形状（`^operator@[^:\s]+:\S.*$`）与账本一致，与 `REQ-72` 同口径；范围/有效期归督导纪律与事后审计，不增机器强检」。 |

## 4. 十六条 P1 修正对照表

| # | 条款 / 验收 | 修正落点 |
|---|---|---|
| P1-1 | `REQ-172` / `AC-198 c2–c4` | 悬空 `dispatch.started` 对账拆为三态：有信封补 `dispatch.ended`（`c2`）、无信封且进程已死补 `supervisor_interrupted`（`c3`）、无信封但进程仍活不结算不重派（`c4`）。 |
| P1-2 | `AC-198 c5` | 补齐空转零账本写入 + 心跳 ≥5s 节流 + `ops.jsonl` 超限轮转 + `logs --tail/--since/--level` 过滤用例。 |
| P1-3 | `AC-199 c4` | 补齐 `c4` case：有范围匹配的阶段委派推进至施工，缺少该阶段委派停于 `BLOCK_CONFIRM_REQUIRED`。 |
| P1-4 | `REQ-173` / `AC-199 c5` | 补队列耗尽两条路径：覆盖里程碑全部 REQ 才进 `stage=close` 交 `REQ-169` 产 L4 唤醒收口；未覆全不进 `stage=close` 仅停机待命。 |
| P1-5 | `AC-200 c3` | 补假 DSH 下 Push 投递成功、Push 失败不阻塞循环而退回 Pull 并记 `ops.jsonl`、非 DSH 宿主不尝试 Push 三路径。 |
| P1-6 | `REQ-175` / `AC-201 c3–c5` | 明确非法三轴或削弱禁写集一律拒派；`c3` 核 `dispatch.requested` 的实际提示词路径与 `sha256`，`c4`/`c5` 分别注入非法三轴与被削弱禁写集断言拒派。 |
| P1-7 | `REQ-176` / `AC-202 c1` | 明确 `task_budget_s` 合法键为 `requirements/arch/management/code`，且经代码核对（`src/codist/worker_config.py:32-43` `WORKER_TYPES`、`src/codist/worker_runtime.py:20` `_ROUND_LIMITS_S`、`src/codist/next_model.py:19` `STAGES`）这四个键属于 **`worker_type` 轴**（独立于 `REQ-141` 的 `stage` 轴，如 `milestones`/`drawing`）；`AC-202 c1` 验收同一 `worker_type`（`management`）在两个 `stage`（`milestones`/`drawing`）下的解析一致。 |
| P1-8 | `AC-202 c3` | 补假时钟失联安全垫三态（只过宽限未到 `timeout_s` / 只到 `timeout_s` 未过宽限 / 两者均满足且无人响应），断言仅最后一种物理兜底回收。 |
| P1-9 | `REQ-177` / `AC-203 c1,c2,c4` | `c1` 补 `stage=close` 触发并断言在途轮未收尾前无文件、收尾后生成指定文件与五项正文；`c2` 断言同日生成 `-NN` 递增新文件；`c4` 断言 worker 写 `dispatch/briefs/` 被拒。 |
| P1-10 | `REQ-178` / `AC-204 c1,c5` | 四类 ARCH 禁区逐条写进 `REQ-178` 正文（删 ADR、推翻 ADR、删层或既有层间边、增删 `technology`），并在 `AC-204 c5` 补新增 ADR 邻近放行边界。 |
| P1-11 | `AC-204 c2–c4` | `c2` 改为裁决按 `REQ-11` 三层落账后从账本重建 L1–L4 并逐层一致；原 `c3` 拆为 `c3`（无独立 `@2` 报告冒充评审被拦）与 `c4`（督导越权改业务文件/测试被拦）；授权 PRD 代签正例保留在 `c5`。 |
| P1-12 | `REQ-179` / `AC-205 c1,c3,c4` | 明确计数事件（`max_rounds_reached` 终态或修轮 `review.received` 仍含 P0/P1）、重置条件（仅 `task.accepted` 或督导介入归零，中间收敛未 `accepted` 不重置）与介入后按 K 重新起算；`c1` 用含一次中间收敛的间隔序列区分累计与连续；`c4` 单列 `BLOCK_AMEND_BUDGET` 停机。 |
| P1-13 | `REQ-180` / `AC-206 c3` | 统一事件形状为 ARCH rev33 已登记的 `supervisor.handover{from_session,to_session,epoch,mode,reason}` 并写明其对应 `REQ-11`/`AC-45` 的 `from/to/reason`；分层区分循环层仅换 `session_id`（同 `AC-17`、无 `loop.stopped/started`）与仓外租约层 `epoch+1`；`c3` 验旧消费者可读前任判断记录且旧 `epoch` 失效。 |
| P1-14 | `AC-206 c2,c4` | 补 `c2`（同一 session 混绑第二个项目被拒、原租约不变并留痕）与 `c4`（未经用户授权仅传 `--takeover` 被拒且原租约不变并留 `capability.denied`，带用户授权 `capability_ref` 时完成对账接管）。 |
| P1-15 | `REQ-181` / `AC-207 c4` | 明确写类临时任务须同时满足工作区独占与 `REQ-140`/`REQ-149` 合法写权（非代码草稿按 `worker_type` 映射，明确排除无已激活图纸 `current` 任务身份的计划外代码写；独占不授权），并在 `c4` 验收「已排空但无任务写权仍拒派」。 |
| P1-16 | `REQ-181` / `AC-207 c3` | 延长至临时任务结束 → 确认前主队列不动 → 确认后只恢复原图与下一合法任务一次。 |

## 5. 验收实测结果（真实输出与边界说明）

| 命令 | 退出码 | 结果摘要 | 原始输出 |
|---|---:|---|---|
| `codist.prd check prd/PRD-0001.md` | **2**（见下说明） | `block=111`（`E_CONFIRMATION_STALE×1`、`E_PRD_BASELINE_PIN×1`、连带既有 `E_AC_UNVERIFIABLE×109`）；`warn=49`（既有 5 + M9 44）。**M9 新条款 0 block**；内存模拟签发并重钉基线至 rev40 后为 **`0` block / `158` warn**。 | `run/09-prd-check.out` |
| rev / reqs / acs / max stmt 核对 | **0** | `rev 40 reqs 181 acs 207`；`max stmt 300`（10 条长度：298/299/292/259/300/235/297/293/299/292）。 | `run/10-prd-counts.out` |
| `AC-198…AC-207` `criterion` ↔ `cases` 核对 | **0** | 10 条 AC 共 44 条 case 全部 `exact_match=True`（`ALL_BIJECTIVE: True`）。 | `run/11-ac-case-bijection.out` |
| `codist.sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定`。 | `run/12-sources-check.out` |

### `prd check` 当前退 `2` 的客观原因（非 rev40 正文缺陷）

与 `PRD39` 相同，`prd check` 默认 `--stage full` 检查两道**督导专有门禁**（均在 worker 禁区内）：
1. `/confirmation/digest` 报 `E_CONFIRMATION_STALE`（合同禁止 worker 跑 `codist.prd confirm`）；
2. `/prd` 报 `E_PRD_BASELINE_PIN`（`docs/prd-contract-baseline.json` 仍钉 rev39，合同禁止 worker 改 `docs/`），导致 109 条历史存量债无法降级为 `E_PRD_CONTRACT_DEBT` warn。

待督导执行以下动作后，`prd check` 即归零为 `exit 0`：
1. 跑 `codist.prd confirm prd/PRD-0001.md --resign --by operator --authorized-by "<当次授权串>"`；
2. 按签名后 rev40 `prd_hash` 重钉 `docs/prd-contract-baseline.json`；
3. 复跑 `codist.prd check prd/PRD-0001.md` 验证 `exit 0`，并按 `VERDICT.md` 发起 astra r2 独立复审；
4. 另行在 `reqdiscuss/codist/coverage.json` 更新 `#13` 的承接理由（P2）。

## 6. 禁区核对

- 唯一修改的受管文件：`prd/PRD-0001.md`（另产 `dispatch/M9/PRD40/{receipt.md, report.md, gates.log, run/*}`）。
- 未触碰 `src/`、`tests/`、`arch/`、`drawings/`、`reviews/`、`reqdiscuss/`、`docs/`、`ledger/`；未跑全量测试套件；未执行任何 Git 写操作。
- 详细哈希与命令输出见 `dispatch/M9/PRD40/receipt.md` 与 `dispatch/M9/PRD40/gates.log`。
