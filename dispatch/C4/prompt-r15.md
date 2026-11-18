# C4-r15：给 14 条「无组件承载」的 REQ 落实归属（唯一改动）

注册门卡在 `E_FIELD_MISSING /artifact/scope`：ARCH 的评审范围 = **本版组件 `req_refs` 并集 − 上一已注册版**
（`src/codist/arch_register.py:_review_scope`）。rev20 组件没变 → 差集为空 → 「空范围不算覆盖」→ 拒绝注册。

而 `arch check` 恰好有 **14 条 `W_ARCH_REQ_UNCOVERED`**：这些 REQ 在 rev19 起就没有任何组件认领。
把它们的归属按真实职责补进对应组件的 `req_refs`，既消掉这 14 条告警，也给出真实的评审范围（差集 = 14 条 REQ）。

## 要认领的 14 条（原文在 `prd/PRD-0001.md`）

REQ-03, REQ-04, REQ-07, REQ-09, REQ-10, REQ-28, REQ-39, REQ-40, REQ-42, REQ-43, REQ-44, REQ-46, REQ-68, REQ-70

## 做法

1. 读 `arch/ARCH-0001.md` 的 16 个组件（`id` / 名称 / 职责描述），为**每一条** REQ 选一个组件：
   依据必须来自「组件自己的文字」与「REQ 原文」的对应，不许按名字望文生义。
   若某条 REQ 横跨两个组件，选**权威归属**那一个（域规则写在哪一层就在哪一层），并在 `report-r15.md` 里
   写一句「为什么不选另一个」。
2. 把该 REQ 加入那个组件的 `req_refs`（保持既有排序风格），**不许删/改任何既有 `req_refs`**，
   不许改组件、层、模块、gaps、migrations、target_state、drivers 的其它内容。
3. `arch/ARCH-0001.md` 顶部 prose 的 rev20 说明里补一句：本轮把 14 条历史未承载 REQ 归位（列 id 与组件）。
4. 重跑证据：`run/02-gate-probes.out`、`run/03-arch-check-after.out`、`run/04-target-tests.out`、
   `run/05-clock-scan.out`（用 `dispatch/C4/run/probe_r12.py` 那条入口；真仓检查必须 0 阻塞）。
   期望：`W_ARCH_REQ_UNCOVERED` 从 14 条降到 **0**，其余告警（5 条获批增长 + 1 条预算未校准）不变。
5. `arch check` 必须仍是 0 阻塞；32 模块定向套件必须全 OK（`tests.test_arch_register` 里若有断言依赖
   「某 REQ 未被承载」的告警条数，按新事实改夹具，不许放宽断言）。

## 收据

`dispatch/C4/report-r15.md`：`STATUS`、14 条逐条「REQ → 组件 + 一句话依据（引用组件文字）」、
每条「为什么不选另一个候选」、新 `arch_hash`/字节/sha256、`arch check` 的告警计数、
`W_ARCH_REQ_UNCOVERED` 是否归零、退出码。

## 硬规矩

- 只改 `arch/ARCH-0001.md` 的 `components[].req_refs` 与顶部 prose，以及必要的测试夹具；
  不改 `src/`、不改 12 条时钟允许清单、不改 gaps/migrations/target_state。
- 不写 `confirmation`（签字由督导做）；不注册/rebuild/全量套件/codex。
