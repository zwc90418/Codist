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


## 上一轮（r1）的 finding 与督导处置（**逐条核，别只看结论**）

r1 结论：`fail`，共 8 条。督导**全部判为成立**，处置如下：

- `ARCH-LAYER`（P1，`/modules/133/layer`）：channel_adapter → channel_probe 合法，缺的是反向使用路径：worker、review、config 都是 CLI，而 /layers/3/depends_on 不含 adapter，service 和 io 也不能导入它。按第 440 行从入口接入真实适配器时，静态导入会触发 E_ARCH_LAYER_IMPORT；只注入 fake 不能证明生产装配成立。worke
  - 修法：指定生产装配入口。可将 channel_adapter 与既有 dsh_bridge 同归 io，由 CLI 构造适配器并注入运行服务；若保留 adapter 层，则显式允许 CLI → adapter，并同步第 13 行与 §3。不要用动态导入绕过门禁。
- `ARCH-M8-SCOPE`（P1，`/target_state/3/statement`）：M8 的机器目标写成「只读四层投影」，但同一行 req_refs 只认领 REQ-164，不含 REQ-169。按 statement 验收会要求 M8 交付 L3/L4，与第 15 行、AC-190 及里程碑草案第 379、406 行直接冲突。
  - 修法：将 statement 改为「账本 L1/L2 只读投影；L3/L4 随 M9 的 REQ-169 交付」。保留现有模块数和 M8 req_refs，不新增 M9 模块。
- `ARCH-ADR-SCOPE`（P1，`/adrs/18/decision`）：ADR-019 是架构决策，但「受审对象只有一个」「报告不得脱离清单验收」没有 type=code 前提。按字面验收本次 type=arch 评审，就必须提供任务 code-bundle；REQ-159 只对代码评审作此要求，REQ-14 与 AC-184 还要求非代码 @2 报告保持原判。
  - 修法：将单一签名明确限定为 type=code，并写明 prd/arch/milestones/drawing 继续绑定各自制品。通道薄协议另起一句，保留其跨类型适用范围。
- `ARCH-ADR-REVISIT`（P2，`/adrs/18/revisit`）：现有推翻条件可用于判断代码清单是否足以表示受审对象，却不覆盖同一 ADR 的另一项决定：即使必接通道无法用 probe/execute 表达 REQ-168 的执行与终态，现有 revisit 也不会触发。
  - 修法：分别写出两项决定的复议条件。通道侧可规定：必接通道有离线回放证明，两方法和共用进程基座无法完成 AC-194 的一项必验行为时，复议协议。
- `ARCH-AC-OWNER`（P2，`/components/12/req_refs`）：REQ-167 已归 agent-channels，但 AC-193/c3 不只是配置校验：N=2 且第二轮仍有 P0/P1 时，第三次 review run 必须在调用通道前拒绝，并落 max_rounds_reached、移交督导。配置、评审入口和终态通知都有模块可承接；第 7–13 行及 M8 目标行没有指出谁执行这道跨组件门。
  - 修法：在 rev29 职责说明中指定一个轮次裁决点：agents_config 仅提供有效上限，review run 在通道调用前执行裁决，worker 收尾复用该结果并交 worker_notifier 通知。引用 AC-193/c3，不必增加模块。
- `ARCH-PROSE-DRIFT`（P3，`arch/ARCH-0001.md 第 14–15 行`）：rev29 说明列出了 target_state 的 REQ 变动，却漏述六个组件的 req_refs 也已变更。其中 /components/0/req_refs/14 新增 REQ-169，是 ledger 对 M9 能力的长期归属，不是 M8 模块登记。
  - 修法：补一句区分组件归属与里程碑交付：「六组件同步补 req_refs；ledger 预认领 M9 的 REQ-169，M8 行仍止于 REQ-168。」
- `ARCH-HANDOFF-DRIFT`（P2，`arch/ARCH-0001.md 第 789–790 行`）：旧切片的「顺延规则写死在这里」仍把督导 tick 归 M8、type=code 报告归 M9，恰与当前里程碑机器块第 379、406 行相反。按这段编 M8 图纸会漏掉代码评审并提前接入督导。
  - 修法：保留 rev18 的历史说明，但在该表及顺延规则前标明已由 rev29 取代，指向当前 M8/M9 机器行；明确 M8 交付代码评审和完工通知，不自动唤醒 tick。
- `ARCH-CONFIRMATION`（P3，`/confirmation/reason`）：签署理由称「ARCH rev28 只钉 PRD rev36」，与第 27–30 行及 rev28 机器块不符：rev28 还将 M7B 六个模块转为 existing。该表述会让签署记录误述父版变更。
  - 修法：改为「从已完成 M7B 六模块转正、钉 PRD rev36 的 ARCH rev28 升版」，其后单独列出 rev29 的变更。

**本轮要做的事**：① 逐条确认上面每条是否**真的**被修好（去文档里找证据，别信这段自述）；② 找修法引入的新问题（尤其是 `channel_adapter` 改归 `io` 后 §3 的分层描述、ADR-019 限定 type=code 后是否与其他类型的现有报告规则打架、以及 §12.2 那句「已被 rev29 取代」的说明是否与 `target_state` 的机器行一致）；③ 仍然只输出约定 JSON。
