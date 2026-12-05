STATUS: done

# M9-PRD41 施工报告（PRD rev40 → rev41）

## 1. 结论摘要

已严格按 `dispatch/M9/PRD41/prompt.md` 与 `dispatch/M9/REVIEW-PRD39/astra-r2-rev40.md`（P0=2 / P1=4，另 P2=1 属 `reqdiscuss/codist/coverage.json` 督导侧范围）完成 `prd/PRD-0001.md` 全部六处修正并升版至 **rev41**：

- `revision`: `40 → 41`，版本记录区首行已按合同原文追加 rev41 记录。
- `rev 41 reqs 181 acs 207 max 300`；M9 十条 REQ 长度均为 235–300（`REQ-172=300`、`REQ-179=300`）；M9 新条款（`/requirements/171..180` 与 `/acceptance/197..206`）**`0` block**；`AC-198…AC-207` 共 **46** 条 case 的 `criterion` `cN` 与 `verify.cases[*].id` **100% 一一对应**（`ALL_BIJECTIVE: True`）；`codist.sources check --prd prd/PRD-0001.md` 退出 **`0`**。
- 既有 171 条 REQ / 197 条 AC / 其余 9 个顶层字段与 `prd/PRD-0001.rev39.json['machine']` **逐项零改动**。
- **需督导裁定的版本号门禁提示（`propose(fix-only)`）**：`codist.prd check` 除预期 `E_CONFIRMATION_STALE` 与 `E_PRD_BASELINE_PIN`（及连带 109 条存量 `E_AC_UNVERIFIABLE`）外，额外报 1 条 **`E_REVISION_NOT_MONOTONIC`**（`/revision`：`revision 必须是 40（已知最大版本 39）`，规则位于 `src/codist/prd_registration.py:514-520`）。原因是 rev40 经 astra r2 判 `fail` 未注册，账本与 `prd/REGISTRY.json` 的最高已注册版本仍为 `39`。本轮 worker 严守「照做，不许换方案」与「只申请、不自裁」，保持 `revision: 41` 落盘，提请督导按第 4 节建议裁定。

## 2. 六处修改对照表（含代码依据）

| # | 级别 | 位置 | 代码依据 | 修正落点 |
|---|---|---|---|---|
| 1 | P0 | `REQ-172` / `AC-198 c3,c6` | `src/codist/ledger_shapes.py:230-242,368`（`DISPATCH_OUTCOMES = {"returned", "timeout", "error"}`）；`src/codist/ledger_view.py:170-198,356`（`_dispatches()` 将全部 `dispatch.ended` 计入 `attempts` 且非 `returned` 视为失败） | `REQ-172`（300 字）改为无信封且子进程死补新事件 `dispatch.reconciled{dispatch_id,reason:"supervisor_interrupted"}`（M9 加性闭集事件、非 ARCH 禁区，不写 `dispatch.ended`、不改 `DISPATCH_OUTCOMES`，fold 关闭在途免 `attempts` 与退避，`REQ-08` 及其 `dispatch.ended` 语义不变）；`AC-198 c3` 同步改写并新增 `c6`（①不产生 `dispatch.ended`、②`attempts` 与退避档位与中断前一致、③混合历史账本 `ledger verify --full` 与 L1/L2 重建不受影响）。 |
| 2 | P0 | `AC-200 c1` | `src/codist/flow_model.py:107`（`Transition(COMPLETED, REVIEWING, "review.requested")`） | 改为「一个 tick 内识别 `.done.json` 并推进首个合法动作，验收与派工分 tick 依序；全程 0 次 Agent 督导调用、0 次新增评审通道调用（通道探针/`review.started` 计数不增），但保留首次进入 `reviewing` 所需的 `review.requested` 事件；复用的是轮内同一份 `@2` 报告（哈希相同）」，同步更新 `c1` 测试方法名。 |
| 3 | P1 | `AC-206 c3` | `src/codist/ledger_shapes.py:345-351`（`supervisor.handover` 必填 `from_session/to_session/epoch/mode/reason`） | 保留温交接悬空拒接与补齐后写完整 `supervisor.handover` 断言，补充「同一条 `supervisor.handover` 分别走新旧读取接口：旧视图的 `from/to/reason` 逐项等于写入的 `from_session/to_session/reason`，同时断言循环未中断（无 `loop.stopped/started`）且旧 `epoch` 会话的后续命令被拒」，同步更新 `c3` 测试方法名。 |
| 4 | P1 | `AC-204 c2` | `REQ-164` / `REQ-169`（L4 仅在 `stage=close` 加载并含受管债务） | 改为分两具夹具：①普通阶段删缓存重建 L1–L3 且不加载 L4；②`stage=close` 加受管债务表夹具，删缓存后由同一事件流与债务快照重建 L1–L4 并逐层比对（L4 含受管债务条目与 `seq`），同步更新 `c2` 测试方法名。 |
| 5 | P1 | `AC-200 c2` | `REQ-174` / `src/codist/ledger_view.py:285-288`（`note.recorded` 的 `affects_current` 语义） | 在三类终态异常之后补充「在途任务收到 `affects_current=true` 的风险 `note` 也暂停该分支、生成合法 `wake_packet.json` 并让 `supervisor wait` 立即返回，无关 note 作为对照不触发」，同步更新 `c2` 测试方法名。 |
| 6 | P1 | `REQ-179` / `AC-205 c5` | `REQ-179` 默认 `K=2` 与去重口径 | `REQ-179`（300 字）明确按未收敛轮计数：同轮既有含 P0/P1 的 `review.received` 又以 `max_rounds_reached` 收尾只计 1 次，下一独立失败轮 +1，介入（`repair`/改图/换组）后从 0 重算；`AC-205` 新增 `c5` 验证同轮双证据只计 1 次（未达 `K=2` 不熔断）→ 下一独立未收敛轮才达 `K=2` 熔断暂停。 |

## 3. 验收实测结果

| 命令 | 退出码 | 结果摘要 | 原始输出 |
|---|---:|---|---|
| `codist.prd check prd/PRD-0001.md` | **2** | `block=112`（`E_REVISION_NOT_MONOTONIC×1`、`E_CONFIRMATION_STALE×1`、`E_PRD_BASELINE_PIN×1`、连带既有 `E_AC_UNVERIFIABLE×109`）；`warn=51`（既有 5 + M9 46）。**M9 新条款 0 block**；内存模拟签发并重钉基线后仅余 `/revision` 1 条 `E_REVISION_NOT_MONOTONIC`（内容级 0 block）。 | `run/05-prd-check.out` |
| rev / reqs / acs / max stmt + 零改动核对 | **0** | `rev 41 reqs 181 acs 207 max 300`；前 171 REQ、前 197 AC、9 项顶层字段全为 `True`。 | `run/06-prd-counts.out` |
| `AC-198…AC-207` `criterion` ↔ `cases` 核对 | **0** | 10 条 AC 共 **46** 条 case 全部 `exact_match=True`（`ALL_BIJECTIVE: True`）。 | `run/07-ac-case-bijection.out` |
| `codist.sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定`。 | `run/08-sources-check.out` |

## 4. `E_REVISION_NOT_MONOTONIC` 说明与下一步建议（提请督导拍板）

- **卡在哪个对象的哪条规则**：`prd/PRD-0001.md` 的 `/revision`（值为 `41`）命中 `src/codist/prd_registration.py:514-520` 的 `E_REVISION_NOT_MONOTONIC`（`revision 必须是 40（已知最大版本 39）`），因为 `rev40` 未在账本与 `prd/REGISTRY.json` 注册。
- **可执行下一步（`propose(fix-only)`）**：
  1. 因 `rev40` 已被 astra r2 判 `fail` 不得注册，建议督导在发起复审/注册前，将本稿机器块 `"revision"` 回调为 `40`（版本记录可保留 rev40+rev41 修订说明或注明 r2 修订仍以 rev40 注册）；
  2. 随后由督导执行 `codist.prd confirm prd/PRD-0001.md --resign --by operator --authorized-by "<当次授权串>"`；
  3. 重钉 `docs/prd-contract-baseline.json` 并复跑 `codist.prd check prd/PRD-0001.md`（预计 `exit 0`，0 block / 160 warn）；
  4. 发起 astra r3 独立复审并通过后注册。

## 5. 禁区核对

- 唯一修改的受管文件：`prd/PRD-0001.md`（另产 `dispatch/M9/PRD41/{receipt.md, report.md, gates.log, run/*}`）。
- 未触碰 `src/`、`tests/`、`arch/`、`drawings/`、`reviews/`、`reqdiscuss/`、`docs/`、`ledger/`；未跑全量测试套件；未执行任何 Git 写操作。
- 详细哈希与命令输出见 `dispatch/M9/PRD41/receipt.md` 与 `dispatch/M9/PRD41/gates.log`。
