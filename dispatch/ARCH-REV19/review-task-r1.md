# 只读独立评审：ARCH-0001 rev19（历史版本补审）

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要修改任何文件，不要相信被评者的自述；
所有事实以仓库里的文件与账本事件为准。允许运行不写盘、不落账的只读命令（例如
`py -m codist.arch check arch/ARCH-0001.rev19.md`），但不要运行 `py -m unittest discover`。

## 被评对象

- `arch/ARCH-0001.rev19.md`：已注册快照，**sha256 = `d1bcb6e4f2e769c083352cb3a9ab00f349748326d96f4f682df2d72f443b4a2f`**，
  **90022 字节**，机器块 `schema=codist/arch@3`、`revision=19`。
- 上一版：`arch/ARCH-0001.rev18.md`（已注册快照，sha256 `246fc920…`，89193 字节，`revision=18`）。
- 上一版评审记录：`reviews/ARCH-0001.rev18.review.json`（`codist/review@2`，pass，0 findings）。
- 账本（只读；用 `py -c` + `codist.ledger_store.Ledger('.').verified_events()` 或直接读
  `ledger/` 均可）：
  - `arch.registered` rev18（seq243）：`arch_hash=fed7b623…`、`component_count=16`、`module_count=97`、
    `prd={id:PRD-0001,rev:32,hash:ce1a577a…}`、`snapshot.sha256=246fc920…`。
  - `arch.registered` rev19（seq245）：`arch_hash=9377c816…`、`component_count=16`、`module_count=97`、
    `prd={id:PRD-0001,rev:33,hash:133accf1…}`、`snapshot.sha256=d1bcb6e4…`。
- 债务清单：`reviews/REVIEW-DEBT.json` 第 22 条（ARCH-0001 rev19，status=placeholder）。

## 本轮范围

rev19 被声明为 **pin-only**：只把 PRD pin 从 rev32 换到 rev33，其余组件、模块、层、依赖、
ADR、技术选型、造买、`current_state`、`drivers` 等一律与 rev18 逐字相同。PRD rev33 是
零内容改动的重落版（只改 `confirmation.by`/授权信息），152 REQ / 178 AC 与 rev32 逐字相同。

**不要要求实现、不要要求注册、不要要求 Git、不要改任何文件。**

## 必须逐条给出的判断点

1. **字节绑定是否成立**：`arch/ARCH-0001.rev19.md` 的实际字节 sha256 与长度是否等于上面的
   `d1bcb6e4…` / 90022；`reviews/ARCH-0001.rev18.review.json` 的 `input.artifact` 是否确实绑定了
   rev18 快照的 `246fc920…` / 89193（两者是同一套绑定口径）。
2. **pin-only 是否真的只动 pin**：解析两个快照的 `codist-arch` 机器块，逐字段比较：
   `prd`、`revision`、`title`、`confirmation` 之外是否**有任何**字段/组件/模块/ADR 发生变化？
   正文（机器块之外）新增/删除的段落是否只是 rev19 变更说明，且没有顺手改组件/模块/ADR？
3. **pin 值与账本一致**：rev19 机器块 `prd={id:PRD-0001,rev:33,hash:133accf1…}` 是否与
   `arch.registered` rev19 事件的 `payload.prd` 逐字一致；`arch_hash`（内容哈希）是否等于
   `9377c816…`；事件里的 `snapshot.sha256` 是否等于被评文件字节哈希。rev18 的 pin/hash 同样核一遍。
4. **文档与账本/债务是否自洽**：rev19 正文声称「按 REQ-100 占位流程登记」、
   「pin-only 没有新增 REQ 范围，`@2` 评审的独立 scope 为空，工具按 fail-closed 拒绝空 scope」。
   这些说法与 `reviews/ARCH-0001.rev19.placeholder.json`、`reviews/REVIEW-DEBT.json` 第 22 条、
   以及工具当前口径是否一致？有没有把「占位」写成「已评审」、把「未验证」写成「已验证」？
5. **补审记录口径**：本次补审将写 `reviews/ARCH-0001.rev19.review.json`（`codist/review@2`），
   绑定上面的快照字节、pin=PRD rev33，`coverage` 允许 `req_refs`/`ac_refs`/`tasks` 为空
   （pin-only），但 `anchors` 必须写实际读过的锚点。这个口径是否成立？有没有遗漏的必核事实？

## 输出格式（必须）

先给一句话结论（`pass` 或 `fail`），再给 findings 表：

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

级别只用 `P0` / `P1` / `P2` / `P3`：

- `P0` / `P1`：阻塞继续派工；不修完不得进入下一步；
- `P2`：不阻塞继续派工，记收口债；收口必须清零；
- `P3`：不阻塞任何门；改了更好，不改也对。

**P0/P1/P2 不许用“已知边界”“后续里程碑再说”之类说法绕过**：本轮能改的文本必须本轮改。
但注意：**修改 ARCH 正文/机器块属于架构变更，必须升 rev20；本轮 worker 无权升版**。
若你认为必须改 ARCH 内容才能过，请在建议改法里明确写「需要 ARCH rev20」，不要自己改文件。

最后单独一行逐字写计数，格式固定：

```
计数：P0=<n> P1=<n> P2=<n> P3=<n>
```

若你认为某条属于“评审者过严”，也照写 finding，但要在“建议改法”里写明为什么可以不改。
