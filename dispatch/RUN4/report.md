# run4 冷启动实验报告（2026-11-10）

## 一句话

**链跑通了，但新规则没咬到。** 五段全部 exit 0、四份制品（PRD / ARCH / 里程碑 / 图纸）全部注册；
独立评审仍是 **PRD fail + 图纸 fail**。与 run3b 相比：图纸意见的阻断项从十项级降到 **4 项**，
但门禁摩擦从 4 次非零升到 **14 次**，PRD 评审换了一种更细的逐 REQ 审计（36 条），两次的
数字不可直接相减。**最要紧的新问题：图纸仍以 `@6` 注册，M5B 的七条 `@7` 规则本次一条都没生效。**

## 环境（与 run3b 同构）

| 项 | 值 |
|---|---|
| 沙箱 | `E:\codist_run4`（冷启动：AGENTS + 30 份讨论 + tool + 插件 + run） |
| 工具 | 当前 `src/codist`，86 文件，`tool_src_tree_sha256=0e77f0cf…b493b8d7`，提交 `05de1ff` |
| 插件 | `plugins/codist` **v0.4.0**，5 文件，`tree_sha256=bc9d38d3…51c486b9` |
| 输入 | 30 份 Markdown（与 run3b 同一份，不含 `2026-11-09-review-reqs.md`），判定表 0 |
| Agent | `codex exec -m gpt-6.1-sol -c model_reasoning_effort=high -s workspace-write` |
| 跑批 | `run/run-all.ps1`，五段串行；**耗时 1:32:02 → 3:08:38 ≈ 97 分钟** |
| 冻结 | `dispatch/RUN4/evidence/00-freeze.txt`；构建脚本 `dispatch/RUN4/build.ps1` |

## 结果

| 阶段 | 产物 | 结果 |
|---|---|---|
| 01 PRD | PRD-0001 **rev1**：105 REQ / 126 AC / 252 cases | 注册（seq2）；exit 0 |
| 02 ARCH | ARCH-0001 **rev1** | 注册（seq3）；exit 0，但注册前 3 次非零 |
| 03 里程碑 | 11 个里程碑 | `milestones confirm` 注册（seq4）；exit 0 |
| 04 图纸 | DRW-0001 **rev1**：8 任务 / 13 AC / 26 cases，`drawing@6` | list+full 均过、注册（seq5）；exit 0 |
| 05 评审 | PRD 评审 **fail**（36 条按 REQ 的 atomicity）；图纸意见 **fail（4 项）** | exit 0 |
| 账本 | 5 条事件：`prd.resigned`、`prd.registered`、`arch.registered`、`milestones.confirmed`、`drawing.validated` | — |

## 与前三次对比

| | run1 | run2 | run3b | **run4** |
|---|---|---|---|---|
| 门禁调用 / 非零 | 53 / 26（49%） | 40 / 6（15%） | 33 / 4（12%） | **52 / 14（27%）** |
| 五段是否跑完 | 是 | 4 段 | 是 | **是** |
| 四份制品注册 | 否 | 否 | 是 | **是** |
| PRD 规模 | — | — | 101 REQ / 121 AC / 242 cases | **105 / 126 / 252** |
| 图纸 | — | — | 7 任务 / 14 AC / 28 cases | **8 任务 / 13 AC / 26 cases** |
| 独立评审 | 图纸 fail 68 项 | PRD+图纸 fail（11 组） | PRD fail（18 条）/ 图纸 fail（RV-09…18） | **PRD fail（36 条）/ 图纸 fail（4 项）** |
| 耗时 | — | — | ≈101 分钟 | **≈97 分钟** |

> 计数口径：`gates.log` 里 `| exit=` 的真实调用，剔除 agent 自己写进去的注解行；
> 请求里的 `prd confirm`、`--help` 探针也计入——与 run3 同口径。

## 进步

1. **图纸意见从“十项级”降到 4 项**：`D-RED`（T08 强制 red）、`D-FIXTURE`（夹具根生命周期）、
   `D-SHAPE`（跨任务 API 形状不足）、`D-NEGATIVE`（纯变换边的负例语义）。四类都是“reviewer
   能指出、但当前机器门判不了”的语义问题，和 M5B 的静态面互补，不是同类。
2. **四份制品一次跑完、全部注册**，占位机制被正确使用（4 份 placeholder，没有伪造 pass）。
3. **新码在真实链路里工作了**：ARCH 阶段的 `E_ARCH_REQ_UNREADABLE` / `E_ARCH_PRD_MISMATCH`
   各出现 20 次——agent 一开始钉错 PRD 版本/漏组件 `req_refs`，被新门挡住后自己改对才注册。

## 新的问题（按优先级）

1. **`@6` 让 M5B 的七条规则空转（最重要）**：DRW-0001 是 `codist/drawing@6`，`do` 字段 0 个，
   因此 `E_STEP_INTENT` / `E_DELIVERABLE_INDEX` / `E_CREATED_COVERAGE` / `E_TECH_SUBSET` /
   `E_WIRING_UNREACHABLE` / `E_TRIGGER_UNKNOWN` 本次**一次都没判**。冷启动要吃到 M5B 的收益，
   必须在 M6 开工时把 `MIN_REGISTERABLE_SCHEMA` 改成 7，并让 skill 明确要求
   `do/intent/expect` 与交付物索引；否则“新版插件”只是版本号变了。
2. **能力索引空转**：图纸意见的 `R-CAP-INDEX` 指出 `evaluate._produced` 只取
   `produces` / `infrastructure.capability`，@6 图没有这些字段 → 评审侧能力闭包为空。
   与第 1 条同根：@6 的旧契约不被新消费者覆盖。
3. **门禁摩擦回升**：14 次非零里，6 次 PRD、3 次 ARCH、1 次 milestones（`--root` 参数）、
   1 次 `drawing check --stage list`、2 次不存在的子命令（`review`、`evaluate`）、1 次 `--help` 探针。
   不存在子命令的探针说明 skill/AGENTS 里可能提到工具没有的命令，或 agent 只能猜；
   这是**可以靠 skill 文案消掉**的噪声。
4. **PRD 评审换了方法**：run3 是 18 条全局 findings，run4 是 36 条逐 REQ 的 atomicity 审计
   （A-xxx），编号/口径完全不同，**不能直接说“翻倍”**。要判断 PRD 质量是否退步，需要人工把
   36 条按“p0/p1/重复”归并一次（本次没做，不冒充结论）。

## 结论与下一步建议

- 这次实验证明：M5B 的机器改进在**真实冷启动里还没有收益**，因为图纸还停在 `@6`；它带来的
  唯一可见摩擦是 ARCH 组件规则（这是规则在工作，不是误报）。
- 建议顺序：① M6 设计先把“新图必须 `@7`”写死（一行常量 + skill 文案），② 用一张 @7 的
  DRW 复跑 run4 的 04 段，看七条规则是挡住真问题还是只增噪声，③ 再决定是否把 `@7` 强制
  推广到所有新图。
- 证据：`dispatch/RUN4/evidence/`（五段自报、gates.log、drawing-opinion、freeze、batch log）；
  沙箱原始件留在 `E:\codist_run4`。
