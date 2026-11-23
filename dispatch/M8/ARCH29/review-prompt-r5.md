# 任务：独立评审 ARCH-0001 rev29（只读，不跑测试套件）

你是独立评审者。被审对象是 `arch/ARCH-0001.md` 的 **rev29**（M8 规划的 ARCH 变更）。
你没有参与它的撰写；你的判定会直接决定它能否 `arch register` 入账。

## 硬约束

- **只读**：不许改任何文件，不许跑 `python -m unittest discover` 或全量套件（会挂死）。
  允许运行只读命令：`python -m codist.arch check arch/ARCH-0001.md`（需要 `PYTHONPATH=src`）。
- 不要凭印象：每条判定都要能指到具体的字段路径或散文行。
- 不接收「假设性风险」：说不清触发条件的不要报。

## 必读

1. `arch/ARCH-0001.md`：开头是 **rev29 变更说明**（散文），其下是 §rev28…历史说明，
   中间一个 ```codist-arch 机器块（rev29 的 JSON），文件末尾是机器块收尾。
2. `arch/ARCH-0001.rev28.md`：上一版全文，用来确认「rev28→rev29 到底改了什么」。
3. `prd/PRD-0001.md` 的机器块：`REQ-12/13/14/16/17` 与 `REQ-158..169` 的 statement 与 AC。
4. `docs/MILESTONES.draft.md`：M8 的范围声明（哪些 REQ 属 M8、哪些属 M9）。
5. 约束实现：`src/codist/arch_model.py`（模块映射与 target_state 关系）、`arch_layers.py`
   （归层与越层导入）、`arch_evidence.py`（PRD pin 核验）、`arch_ratchet.py`（规模棘轮）。
6. `arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json`。

## 要判的七件事（逐条给结论）

1. **PRD pin**：`prd` 是否恰好 `{id:"PRD-0001", rev:37, hash:<registry 里 rev37 的 prd_hash>}`，
   且 `prd/REGISTRY.json` 里 rev37 已登记。
2. **模块登记是否与 REQ 对得上**：13 个 planned 模块
   （`review_lenses`/`arch_rubric`/`review_report`/`code_bundle`/`worker`/`worker_status`/
   `worker_notifier`/`ledger_view`/`deferred_resume`/`teaching_cards`/`agents_config`/`config`/
   `channel_adapter`）是否覆盖 `REQ-12/13/14/16/17` 与 `REQ-158..168` 的**全部可机检条款**，
   有没有哪条 REQ 的硬条款没有模块承接，或者某模块其实无处安放（职责重复）。
3. **归层是否正确**：每个模块的 `layer` 是否与它实际要干的活一致；按 `arch_layers` 的
   依赖方向（domain ← service ← io/cli，adapter → io/domain），**预判**这些模块落地后会不会
   被迫写出越层导入。特别是：`worker`（cli）要驱动 `worker_status`（io）与 `worker_notifier`（io）、
   `ledger_view`（service）要读写缓存、`agents_config`（io）与 `config`（cli）的切分、
   `review_report`（service）要重生成派生视图、`channel_adapter`（adapter）要 import `channel_probe`（io）。
4. **组件归属**：13 个模块落到 `review`/`worker-runtime`/`ledger`/`plan`/`tooling`/`agent-channels`
   六个组件是否合理；组件的 `req_refs` 认领是否与 `target_state` 的 `M8` 行一致。
5. **ADR-019**：它是否是一条真正的架构决策（有 gap/options/decision/revisit），
   还是把实现细节包装成 ADR；`revisit` 的推翻条件是否可判。
6. **散文与机器块一致**：rev29 说明里的每一条声称（13 个模块、层/组件、REQ 认领范围、
   M9 不登记 `REQ-169` 模块、棘轮基线留到 rev30）是否与机器块、与 `docs/MILESTONES.draft.md` 一致；
   有没有「说明了但没做」或「做了但没说」。
7. **M8 收口风险**：以 rev28→rev29 这一步的边界看，是否引入了必须回退 PRD 或重设计分层的风险。

## 特别提醒（别误报）

- `REQ-169`（L3/L4 投影）**故意**不登记模块，它归 M9；`target_state` 的 `M8` 行只认领到 `REQ-168`。
- 13 个模块**故意**保持 `status: "planned"`：源码尚未落地，此时写 `existing` 才是错的。
- 棘轮基线**故意**不在此版收紧，rev28 说明里承诺的「due=M8」由同属 M8 的 rev30 兑现。
- `arch check` 现在会打印 `W_ARCH_RATCHET_APPROVED` 与 `W_ARCH_BUDGET_UNCALIBRATED`，
  它们是既有告警，不是本版引入。

## 输出（只输出这一段 JSON，不要别的话）

```json
{
  "conclusion": "pass 或 fail",
  "brief": "120 字以内：这一版改了什么、你判它成立的理由",
  "findings": [
    {
      "code": "短码，如 ARCH-MODULE-GAP / ARCH-LAYER / ARCH-PIN / ARCH-PROSE-DRIFT / ARCH-ADR",
      "path": "字段路径或行号，如 /modules/122/layer 或 第 9 行",
      "severity": "P0|P1|P2|P3",
      "message": "问题是什么，为什么这样就不成立",
      "fix": "可执行修法"
    }
  ]
}
```

判定口径：有任何 P0/P1 就是 `fail`；只有 P2/P3 可给 `pass` 但必须在 `findings` 里列全。
没问题就给 `conclusion: "pass"` 与空 `findings`。


## 上一轮（r4）的 finding 与督导处置（**逐条核，别只看结论**）

r4 结论：`pass`，共 4 条。督导**全部判为成立**，处置如下：

- `ARCH-LAYER-DIRECTION`（P3，`/layers/4/definition；arch/ARCH-0001.md 第 450–452、1255–1258 行`）：r3 指出的 DSH 示例已改为 io 的例子，但新定义把方向写反了：“只可被 io/domain 依赖”表示 io/domain → adapter。实际允许的是 adapter → io/domain；按 arch_layers.py 第 332–335 行，反向导入会被拒。13 个 M8 模块均不在 adapter 层，不阻塞本次装配。
  - 修法：改为“adapter 层可依赖 io/domain；当前其他层均未声明对 adapter 的依赖”。把“由 CLI 构造后注入”明确限定为归在 io 层的真实通道实现。
- `ARCH-AGENT-LAYER-SUMMARY`（P3，`arch/ARCH-0001.md 第 443–454 行；/layers/5/definition；/layers/5/depends_on`）：r3 指出的依赖规则已修好：第 453–454 行区分外部进程与仓内 agent 层，后者可依赖 cli/service。但同节第 444 行的层总览仍只把 agent 定义为“外部进程边界”，漏掉机器块声明的仓内交互面。
  - 修法：将第 444 行改为“agent（仓内提示词、note 等交互面；外部 agent 进程边界另见下文）”，保留现有 depends_on。
- `ARCH-MODULE-COUNT-PROSE`（P3，`arch/ARCH-0001.md 第 321–328 行；/modules`）：第 323 行仍称 107 existing、8 planned 是“本版机器块”的计数；rev29 实为 121 existing、13 planned。第 327 行标明明细表来自 rev23，但没有消除前一句对本版的错误指称。
  - 修法：把第 321–328 行的合计和明细统一标为 rev23 快照；说明 rev29 的现行清单以 /modules 和 /target_state/3/modules 为准。
- `ARCH-MILESTONE-SCOPE-NOTE`（P3，`docs/MILESTONES.draft.md 第 7–9、64–71、373–411 行；arch/ARCH-0001.md 第 631、702–708、801–806、823–826 行`）：r3 的两处定位已修好，ARCH 内的替代说明与里程碑机器行也一致：代码评审归 M8，自动 tick 归 M9。但里程碑草案第 8–9 行仍把 rev23 散文与机器块并列为现行依据；按第 64–71 行排图会把两者排反。
  - 修法：在里程碑草案开头明确 M8/M9 的现行范围只取文末同名机器行；保留 rev23 原文并标为历史，不改 ARCH 的 M8 认领。

**本轮要做的事**：① 逐条确认上面每条是否**真的**被修好（去文档里找证据，别信这段自述）；② 找修法引入的新问题（尤其是 §3 的分层描述与机器块 `/layers` 是否一致、ADR-019 限定 type=code 后是否与其他类型的现有报告规则打架、以及各条「已被 rev29 取代」的说明彼此是否矛盾）；③ 仍然只输出约定 JSON。
如果确实已经没有 P0/P1/P2，就判 `pass` 并只列 P3 或空 findings。
