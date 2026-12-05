# B32 F-06 组合路径定向调查：持久化/内存标记与授权丢失

## 结论

1. **Astra r4 组合 P1 已在仓外临时目录动态复现，且穷尽三因子 27 格真值表后确认还存在对称的「第三格反例族」**：
   - **缺授权平面反例（Astra r4 P1 · 真值表 #04 与同族 #07）**：当持久化签名 `bl-*` 带非空累计标记（`P = D` 或 `P = D'`）、热 `BundleProducer` 内存标记为 `M = None`、且 `ca-*` 缺失（`A = 无`）时，[`BundleProducer._snapshot`](../../src/codist/supervisor_bundle.py#L258-L260) 只检查 `self.cumulative_bundle_sha256`（`M`），随后进入普通 `_extract_snapshot` 并通过 [`publish_bundle`](../../src/codist/supervisor_bundle.py#L230-L233) 原子覆写原冻结累计 `task.diff` 与 `code-bundle.json`。
   - **有授权平面对称反例（第三格反例族 · 真值表 #11 与 #17，及 `bl-*` 缺失/异身份）**：当 `ca-*` 合法同身份（`A = 合法(I, D)`）且热实例内存标记匹配（`M = D`），但持久化 `bl-*` 为无标记（`P = 无`）、异值标记（`P = D'`）、被删除或身份被篡改时，[`BundleProducer._snapshot`](../../src/codist/supervisor_bundle.py#L261-L266) 从未调用 [`load_persisted_baseline`](../../src/codist/supervisor_bundle_state.py#L323-L327)，热实例仍会放行采纳并落盘 `adm-*`/`rd-*`/`rdc-*`，而后续冷恢复 [`BundleProducer.recover`](../../src/codist/supervisor_bundle.py#L251-L256) 读到无标记/异值/缺失/报错，造成热采纳与冷恢复状态分裂。
2. **推荐方案 B（双向对称守卫，仅原地替换 [`src/codist/supervisor_bundle.py`](../../src/codist/supervisor_bundle.py#L259-L263) 第 `259`、`263` 两行，总行数保持 `400/400` 行，`supervisor_bundle_state.py` 保持 `398` 行零改动）**：
   - 缺 `ca-*` 时（`:259`）：内存标记非空 **或** `load_persisted_baseline` 返回含 `"cumulative_bundle_sha256"` 键的记录，即在工作树扫描前抛 `E_REVIEW_RECORD_STALE /host-state`；
   - 有 `ca-*` 时（`:263`，位于 `/root`、`/round` 与 `/identity` 核对之后）：内存标记不等于 `digest` **或** `load_persisted_baseline` 缺失 **或** 其 `cumulative_bundle_sha256 != digest`，即在工作树扫描前抛 `E_REVIEW_RECORD_STALE /host-state`。
3. **收敛判定：`GO`（无需第三轮独立调查）**。方案 B 将 `P × M × A` 全部 27 格收敛为唯一普通派工格 `#01 (P=无, M=无, A=无)` 与唯一累计派工格 `#14 (P=同值 D, M=同值 D, A=合法(I, D))`，其余 25 格及损坏/回滚衍生状态 100% 扫描前拒绝，内存中实跑既有 `28` 项离线单测与新增对称反例全部通过，施工后直接送 **astra r5** delta 终审即可收敛。

---

## 完整真值表

### 1. 符号定义与正规模式边界

记当前派工身份为 $I = (\text{task}, \text{dispatch\_id}, \text{run\_id})$，目标累计包摘要为 $D \in \text{Hex64}$，另一合法 64 位小写 hex 摘要为 $D' \neq D$：

- **持久化基线标记 $P$**（由 [`HostBundleState.load_persisted_baseline`](../../src/codist/supervisor_bundle_state.py#L323-L327) 验签读取 `mreg-I` 与 `bl-I`）：
  - `无`：细分为 **`P0a`（已注册普通派工：`mreg-I` 与 `bl-I` 均验签通过，且 `bl-I` 不含 `"cumulative_bundle_sha256"` 键）** 与 **`P0b`（未持久化注册：`mreg-I` 不存在或 `register_managed_dispatch(..., baseline_doc=None)`，返回 `None`）**；
  - `同值 (D)`：`bl-I` 验签通过且 `doc["cumulative_bundle_sha256"] == D`；
  - `异值 (D')`：`bl-I` 验签通过且 `doc["cumulative_bundle_sha256"] == D'`（$D' \neq D$）。
- **内存 `BundleProducer` 标记 $M$**（[`self.cumulative_bundle_sha256`](../../src/codist/supervisor_bundle.py#L246-L249)，构造器 `:249` 已前置拒绝一切非 `None` 且非 64-hex 入参）：`无 (None)` / `同值 (D)` / `异值 (D')`。
- **授权记录 `ca-I` 状态 $A$**（[`st._read_signed(_state_name("ca", ...))`](../../src/codist/supervisor_bundle.py#L258)）：
  - `无`：`ca-I` 不存在；
  - `合法同身份 (I, D)`：`ca-I` 验签通过且 `(task, bundle_sha256, dispatch_id, run_id) == (task, D, dispatch_id, run_id)`（设 `round_num == 1` 且材料未漂移）；
  - `异身份或异摘要`：细分为 **`A_id`（验签通过但 `(task, dispatch_id, run_id)` 异身份或摘要非 64-hex）** 与 **`A_dig`（验签通过、同身份 $I$，但摘要为 $D_{\text{ca}} \neq D$）**。

### 2. 三因子 27 格主真值表（`P × M × A`）

| # | persisted `P` | 内存 `M` | `ca-*` `A` | 状态语义归属 | 应允许/拒绝（期望契约） | 当前 r3 实际行为（`file:line`） | 一致性 / 结论 |
|---:|---|---|---|---|---|---|---|
| 01 | 无 (`P0a`/`P0b`) | 无 | 无 | **普通派工** | **允许**（零改动报 `/changed`，真实 delta 普通提取发布） | **允许**：`:258` `auth is None` → `:259` `False` → `:260` `_extract_snapshot` | 一致（普通正例） |
| 02 | 无 | 同值 `D` | 无 | 损坏/分裂 | **拒绝**（`STALE /host-state`） | **拒绝**：`:259` `M is not None` 抛 `requires dispatch authorization` | 一致 |
| 03 | 无 | 异值 `D'` | 无 | 损坏/分裂 | **拒绝**（`STALE /host-state`） | **拒绝**：`:259` `M is not None` 抛 `requires dispatch authorization` | 一致 |
| **04** | **同值 `D`** | **无** | **无** | **损坏/授权丢失 + 未标记热实例** | **拒绝**（`STALE /host-state`，禁回退覆写） | **错误允许**：`:259` 仅看 `M` 为 `None`，进 `:260 → :288 → :231-233` **覆写累计包** | **不一致（Astra r4 P1）** |
| 05 | 同值 `D` | 同值 `D` | 无 | 累计派工缺授权/授权丢失 | **拒绝**（`STALE /host-state`） | **拒绝**：`:259` 抛 `requires dispatch authorization` | 一致 |
| 06 | 同值 `D` | 异值 `D'` | 无 | 损坏/分裂 + 缺授权 | **拒绝**（`STALE /host-state`） | **拒绝**：`:259` 抛 `requires dispatch authorization` | 一致 |
| **07** | **异值 `D'`** | **无** | **无** | **损坏/授权丢失 + 未标记热实例** | **拒绝**（`STALE /host-state`，`P` 非空禁普通回退） | **错误允许**：`:259` 未读 `bl-*`，进 `:260 → :231-233` **覆写累计包** | **不一致（与 #04 同源）** |
| 08 | 异值 `D'` | 同值 `D` | 无 | 损坏/分裂 + 缺授权 | **拒绝**（`STALE /host-state`） | **拒绝**：`:259` 抛 `requires dispatch authorization` | 一致 |
| 09 | 异值 `D'` | 异值 `D'`/`D''` | 无 | 累计缺授权/分裂 | **拒绝**（`STALE /host-state`） | **拒绝**：`:259` 抛 `requires dispatch authorization` | 一致 |
| 10 | 无 | 无 | 合法 `(I, D)` | 损坏/孤立授权 | **拒绝**（`STALE /host-state`） | **拒绝**：`:263` `D != None` 抛 `does not match baseline marker` | 一致（r3 已修） |
| **11** | **无 (`P0a`/`P0b`)** | **同值 `D`** | **合法 `(I, D)`** | **损坏/基线回滚无标记或缺失** | **拒绝**（`STALE /host-state`，持久化标记必同值） | **错误允许**：`:261-266` 未读 `bl-*`，**热实例直接采纳并完成评审**，冷 `recover` 失配 | **不一致（第三格反例 ①）** |
| 12 | 无 | 异值 `D'` | 合法 `(I, D)` | 损坏/分裂 | **拒绝**（`STALE /host-state`） | **拒绝**：`:263` `D != D'` 抛 `does not match baseline marker` | 一致 |
| 13 | 同值 `D` | 无 | 合法 `(I, D)` | 分裂（内存未标记热实例） | **拒绝**（`STALE /host-state`） | **拒绝**：`:263` `D != None` 抛 `does not match baseline marker` | 一致（r3 已修） |
| **14** | **同值 `D`** | **同值 `D`** | **合法 `(I, D)`** | **累计派工（round 1）** | **允许**（仅 `round==1` 且材料/门禁零漂移采纳 `D`） | **允许**：`:261-266` 核验通过，返回 `(snap, adopted, mkey)` | 一致（累计正例） |
| 15 | 同值 `D` | 异值 `D'` | 合法 `(I, D)` | 分裂（内存异值热实例） | **拒绝**（`STALE /host-state`） | **拒绝**：`:263` `D != D'` 抛 `does not match baseline marker` | 一致 |
| 16 | 异值 `D'` | 无 | 合法 `(I, D)` | 损坏/分裂 | **拒绝**（`STALE /host-state`） | **拒绝**：`:263` `D != None` 抛 `does not match baseline marker` | 一致 |
| **17** | **异值 `D'`** | **同值 `D`** | **合法 `(I, D)`** | **损坏/基线标记漂移为 `D'`** | **拒绝**（`STALE /host-state`，`P != D` 禁采纳） | **错误允许**：`:261-266` 未读 `bl-*`，**热实例直接采纳并完成评审**，冷 `recover` 读出 `D'` | **不一致（第三格反例 ②）** |
| 18 | 异值 `D'` | 异值 `D'`/`D''` | 合法 `(I, D)` | 损坏/分裂 | **拒绝**（`STALE /host-state`） | **拒绝**：`:263` `D != M` 抛 `does not match baseline marker` | 一致 |
| 19 | 无 | 无 | 异身份 `A_id` / 异摘要 `A_dig` | 跨身份复制或异摘要授权 | **拒绝**（`A_id` 报 `/identity`；`A_dig` 报 `/host-state`） | **拒绝**：`A_id` 在 `:262` 报 `/identity`；`A_dig` 在 `:263` 报 `/host-state` | 一致 |
| 20 | 无 | 同值 `D` | `A_id` / `A_dig(D_ca!=D)` | 跨身份或异摘要授权 | **拒绝**（`/identity` 或 `/host-state`） | **拒绝**：`A_id` 命中 `:262`；`A_dig`（`D_ca != D`）命中 `:263` | 一致 |
| **21** | **无** | **异值 `D'`** | **`A_id` / `A_dig`** | **跨身份或异摘要授权** | **拒绝**（`/identity` 或 `/host-state`） | `A_id` 或 `D_ca != D'` 拒绝；**若 `A_dig` 恰好 `D_ca == D'` 且磁盘包为 `D'` 则退化同 #11 错误放行** | **`D_ca==M!=P` 同 #11 缺口** |
| 22 | 同值 `D` | 无 | `A_id` / `A_dig` | 跨身份或异摘要授权 | **拒绝**（`/identity` 或 `/host-state`） | **拒绝**：`A_id` 命中 `:262`；`A_dig` 命中 `:263` | 一致 |
| 23 | 同值 `D` | 同值 `D` | `A_id` / `A_dig(D_ca!=D)` | 跨身份或异摘要授权 | **拒绝**（`/identity` 或 `/host-state`） | **拒绝**：`A_id` 命中 `:262`；`A_dig` 命中 `:263` | 一致 |
| **24** | **同值 `D`** | **异值 `D'`** | **`A_id` / `A_dig`** | **跨身份或异摘要授权** | **拒绝**（`/identity` 或 `/host-state`） | `A_id` 或 `D_ca != D'` 拒绝；**若 `A_dig` 恰好 `D_ca == D'` 且磁盘包为 `D'` 则退化同 #17 错误放行** | **`D_ca==M!=P` 同 #17 缺口** |
| 25 | 异值 `D'` | 无 | `A_id` / `A_dig` | 跨身份或异摘要授权 | **拒绝**（`/identity` 或 `/host-state`） | **拒绝**：`A_id` 命中 `:262`；`A_dig` 命中 `:263` | 一致 |
| 26 | 异值 `D'` | 同值 `D` | `A_id` / `A_dig(D_ca!=D)` | 跨身份或异摘要授权 | **拒绝**（`/identity` 或 `/host-state`） | **拒绝**：`A_id` 命中 `:262`；`A_dig` 命中 `:263` | 一致 |
| 27 | 异值 `D'` | 异值 `D'` | `A_id` / `A_dig` | `A_id` 跨身份；若 `A_dig == D'` 且磁盘非 `D'` 为篡改，若全套为 `D'` 则等价重命名 #14 | `A_id` 或磁盘包不等 `D'` **拒绝**；全套同指合法累计包 `D'` 则等价 #14 | `A_id` 命中 `:262`；磁盘包非 `D'` 命中 `:266 → :151` `/artifact` | 一致 |

### 3. 损坏、回滚与非正规边界态补充表

| 边界状态 | 应允许/拒绝 | 当前 r3 行为 | 方案 B（`:259` + `:263`）行为 |
|---|---|---|---|
| `ca-*` JSON 损坏 / 未签名 / HMAC 失败 / schema 不符 | **拒绝** `STALE /host-state` | `:258` `_read_signed` 抛 `STALE /host-state` | 保持一致（`:258` 立即拒绝） |
| `mreg-*` 或 `bl-*` JSON 损坏 / HMAC 失败 / 内部 `(task, did, rid)` 异身份 | **拒绝** `STALE /host-state` | **当 `M=None, A=None` 或 `M=D, A=Valid(I,D)` 时未读 `bl-*`，错误放行！** | `:259` 与 `:263` 调 `load_persisted_baseline` 立即抛 `STALE /host-state` |
| `bl-*` 含 `"cumulative_bundle_sha256": null` 或非 64-hex 字符串 | **拒绝** `STALE /host-state` | **`M=None, A=None` 时未读 `bl-*` 错误放行**（若仅写 `doc.get(...) is not None` 亦会漏过 `null`） | `:259` 用 `"cumulative_bundle_sha256" in doc` 拦截 `null`/非法值；`:263` 用 `doc.get(...) != digest` 拦截 |
| 签发入口 `authorize_cumulative_bundle` 面对缺失/未标记/异值/异身份 `bl-*` 或非法摘要 | **拒绝**（无 `ca-*` 创建） | `:169-171` 分别报 `/identity`、`/bundle_sha256`、`E_FIELD_MISSING`、`STALE /host-state` | 保持不变（已通过 Astra r4 第 1 项） |
| 合法 `ca-*` 在 `round >= 2` 请求进入 | **拒绝** `/round` | `:261` 抛 `E_FIELD_OUT_OF_RANGE /round` | `:261` 仍位于 `:263` 之前，保持不变 |

---

## 根因与动态复现

### 1. 静态根因定位

- **根因 ①（缺授权回退只认内存标记，对应 #04/#07）**：[`src/codist/supervisor_bundle.py:258-260`](../../src/codist/supervisor_bundle.py#L258-L260) 中，当 `ca-(task, dispatch_id, run_id)` 读取为 `None` 时，第 `259` 行仅判断 `if self.cumulative_bundle_sha256 is not None:`。若调用方持有同一 `(task, dispatch_id, run_id)` 但构造时传入 `cumulative_bundle_sha256=None` 的热 `BundleProducer` 实例（如 [`tests/test_supervisor_bundle.py:1328-1331`](../../tests/test_supervisor_bundle.py#L1328-L1331) 中的 `other`），且 `ca-*` 已丢失/未签发，`:259` 求值为 `False`，直接落入 `:260` `_extract_snapshot`。此时 [`check_round_consistency`](../../src/codist/supervisor_bundle_state.py#L352-L356) 因原累计包 `pub-*` 的 `request_sha256 == ""` 不拦截首轮请求，一旦工作树存在真实改动且快照门禁退 `0`，[`_produce_with_key`](../../src/codist/supervisor_bundle.py#L287-L289) 以 `adopted=None` 调 [`publish_bundle`](../../src/codist/supervisor_bundle.py#L230-L233) 覆写 `dispatch/<task>/task.diff` 与 `code-bundle.json`。
- **根因 ②（有授权采纳只认内存标记，对应第三格反例 #11/#17）**：[`src/codist/supervisor_bundle.py:261-266`](../../src/codist/supervisor_bundle.py#L261-L266) 在核验 `ca-*` 时，第 `263` 行仅核对 `if digest != self.cumulative_bundle_sha256:`，全程未调用 [`st.load_persisted_baseline`](../../src/codist/supervisor_bundle_state.py#L323-L327)。因此「签发时核持久化基线（`:170-171`）、采纳与缺授权时只核内存字段（`:259,:263`）」形成了存储层与内存层脱钩：一旦签发后 `bl-*` 被回滚为无标记、改写为异值/异身份或被删除，热标记实例仍可成功采纳并完成评审，破坏持久化基线作为宿主唯一恢复真相源的不变式。

### 2. 仓外临时目录动态复现事实（零触碰仓内文件）

在 `PYTHONDONTWRITEBYTECODE=1` + `python -X utf8 -B` 及完全位于仓外的 `TemporaryDirectory` 中（复核仓内 `supervisor_bundle.py` SHA-256 `f5e8900a00d2be93f66c1215daf84ead63078f0c324d33b932953ae2a07a146f`、`supervisor_bundle_state.py` SHA-256 `9c4de131943fceeb4f17e73121c3ab95839c107c445a74cac4d58aab19411d98` 与 T02 `code-bundle.json` `0e664055…` 前后逐字节未变），动态实跑结果如下：

1. **复现 Astra r4 组合 P1（`P = D`, `M = None`, `A = None`）**：
   - 按 `test_supervisor_bundle.py:1321-1347` 注册带标记 `prod`（`bl-*` 持久化标记 `6d38be2f…`）并签发 `ca-*`；构造同身份 `other = BundleProducer(..., cumulative_bundle_sha256=None)`。
   - `ca-*` 在场时：`other.handle_request` 命中 `:263` 抛 `E_REVIEW_RECORD_STALE`。
   - 删除 `ca-*` 并写入 `src/new.py` 后：原始带标记 `prod` 与 `BundleProducer.recover` 均命中 `:259` 拒绝；**但调用 `other.handle_request` 直接成功返回并触发 1 次评审（`rdc-*` 为 `completed`）**：
     - `bundle.changed` 从原累计 `('src/thing.py', 'src/undeclared.py')` 被替换为仅 `('src/new.py',)`；
     - `code-bundle.json` SHA-256 从 `6d38be2fab538df2394d912fb999d46a7d9bd43134f47d1c42c8e558839af967` 被覆写为 `1114e1f0671727f51020cbfdfc15b12fb4fbf57fa82e01298e1d5b74fb4aa933`；
     - `task.diff` SHA-256 从 `43cd5fe41417e4f9122c93f94088326a76296945b60701efd3e58eb75541d453` 被覆写为 `57aa2dc1cd9d17fa26a6373c48e28c800eae060d275baff5e13291f537a4d4ef`。
2. **复现第三格反例族（`M = D`, `A = 合法(I, D)`，而 `bl-*` 失配/缺失/异身份）**：
   - 在签发 `ca-*` 后保留 `ca-*` 不动，分别对 `bl-*` 执行四种持久化状态变异再调用热实例 `prod.handle_request`：
     - `bl-*` 去掉 `cumulative_bundle_sha256`（#11 `P = 无`）：`prod.handle_request` **成功完成评审（`review_calls=1, rdc=completed`）**，而 `recover()` 返回 `marker=None`；
     - `bl-*` 改写 `cumulative_bundle_sha256 = "0"*64`（#17 `P = D'`）：`prod.handle_request` **成功完成评审**，而 `recover()` 返回 `marker="0"*64`；
     - 删除 `bl-*`（#11 `P = 缺失`）：`prod.handle_request` **成功完成评审**，而 `recover()` 返回 `None`；
     - `bl-*` 改写 `run_id = "other-run"`（`P` 异身份）：`prod.handle_request` **成功完成评审**，而 `recover()` 抛 `E_REVIEW_RECORD_STALE: /host-state: persisted baseline identity mismatch`。

---

## 最小修复设计

### 1. 方案对比与对任务 3 修法的评估

| 方案 | 改动点 | 闭合范围与残余风险 | 行数与影响面 | 结论 |
|---|---|---|---|---|
| **方案 A**（任务 3 基础修法：仅守缺 `ca-*` 分支） | 仅改 `supervisor_bundle.py:259`：缺 `ca-*` 且内存无标记时调 `load_persisted_baseline` 查持久化标记。 | 关闭 #04/#07（Astra r4 P1），**但保留 #11/#17 第三格反例族**（有 `ca-*` 时热标记实例仍不核对持久化 `bl-*`，Astra r5 存在对偶复发风险）。 | `supervisor_bundle.py` `400 → 400` 行；`state` 零改动。 | 仅闭合单侧，不推荐单独采用 |
| **方案 B（推荐）**（缺 `ca-*` 分支 + 有 `ca-*` 分支双向核对 `load_persisted_baseline`） | 原地替换 `supervisor_bundle.py:259` 与 `:263` 两行，统一强制三方不变式：普通回退要求 `M is None` 且已持久化 `bl-*` 不含标记键；累计采纳要求 `M == digest` 且已持久化 `bl-*` 存在并满足 `doc.get("cumulative_bundle_sha256") == digest`。 | **27 格与损坏衍生状态全闭合**：同时消灭 Astra r4 P1（#04/#07）与对称第三格反例（#11/#17 及 `bl-*` 删除/异身份/`null` 篡改），冷热行为严格同构。 | `supervisor_bundle.py` **`400 → 400` 行（净增 `0` 行）**；`supervisor_bundle_state.py` `398` 行零改动。 | **最优推荐** |

### 2. 五类场景误伤、错误码/路径与副作用顺序核查（任务 3）

1. **正常普通派工（零误伤）**：[`wrap_execute`](../../src/codist/supervisor_bundle.py#L384-L389) 在无 `cs-*` 时以 `digest=None` 调 [`_persist_baseline_doc`](../../src/codist/supervisor_bundle.py#L308)，落盘的 `bl-*` **不含 `"cumulative_bundle_sha256"` 键**。运行时 `auth is None`、`M is None`，`:259` 调 `load_persisted_baseline` 得到 `doc` 且 `"cumulative_bundle_sha256" in doc` 为 `False`，原样进入 `:260` `_extract_snapshot`（零改动报 `E_FIELD_OUT_OF_RANGE /changed`，真实 delta 正常发布评审）。
2. **标记派工 / 正式累计链路（零误伤）**：正式 `cs-* → wrap_execute → ca-*` 与直接签发正例均满足 `bl["cumulative_bundle_sha256"] == M == auth["bundle_sha256"] == D`；`ca-*` 在场时通过 `:263`，`ca-*` 丢失时无论热标记实例、冷恢复实例还是同身份未标记 `other` 实例均在 `:259` 扫描前被拒。
3. **异身份 baseline（零误伤，篡改即拒）**：其它派工的 `bl-*` 按 `state_name("bl", task, did, rid)` 独立寻址互不干扰；若将异身份签名记录覆盖到当前 `mreg-*` 或 `bl-*` 文件名，`load_persisted_baseline`（[`supervisor_bundle_state.py:325-326`](../../src/codist/supervisor_bundle_state.py#L325-L326)）立即抛 `E_REVIEW_RECORD_STALE /host-state`；跨身份复制 `ca-*` 仍在 `:262` 先报 `E_REVIEW_RECORD_STALE /identity`（早于 `:263`）。
4. **缺失 baseline（普通路径零误伤，累计孤立授权阻断）**：
   - 对未调 `register_managed_dispatch` 的普通单测 `BundleProducer`（如 [`test_supervisor_bundle.py:382,1477,1812`](../../tests/test_supervisor_bundle.py#L382)）或 `register_managed_dispatch(..., baseline_doc=None)`（[`supervisor_bundle_state.py:314`](../../src/codist/supervisor_bundle_state.py#L314)）：`auth is None` 且 `M is None` 时，`load_persisted_baseline` 调 `_read_signed(..., state_dir(create=False))` 直接返回 `None`（**不建宿主目录、不触碰 `host.key`**），`:259` 放行普通提取，零误伤！（注：故 `:259` 不可误把 `doc is None and mreg exists` 当累计标记拒绝，以免违背 `baseline_doc=None` 公开签名契约。）
   - 对 `auth is not None` 的累计采纳路径（`:263`）：合法 `ca-*` 签发前置已要求持久化 `bl-*` 存在（`:170`），因此 `:263` 遇到 `doc is None` 必属签发后基线丢失/回滚，立即以 `E_REVIEW_RECORD_STALE /host-state` 阻断。
5. **错误码/路径与副作用顺序完全一致**：
   - **`:259`（缺 `ca-*`）**：先短路内存 `self.cumulative_bundle_sha256 is not None`，为空时再查 `load_persisted_baseline`；用 `"cumulative_bundle_sha256" in doc`（而非 `doc.get(...) is not None`）可一并拦截 `"cumulative_bundle_sha256": null` 篡改。触发时在 `_extract_snapshot` / `_scan_worktree`、快照物化、门禁执行、`_claim_admission`（零 `adm-*`）、`publish_bundle`（原累计 bundle/diff 字节不变）、`claim_round_invocation`（零 `rd-*`）与 `invoke_review`（零评审）之前抛 `E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization`（首轮 `prior is None` 时 `rb-*` 绑定行为与既有 `live`/`recovered` 完全一致）。
   - **`:263`（有 `ca-*`）**：严格保持 `:261`（`/root`、`/round`）→ `:262`（`/identity`）→ `:263`（先短路内存 `digest != self.cumulative_bundle_sha256`，再核 `load_persisted_baseline`，抛 `E_REVIEW_RECORD_STALE: /host-state: cumulative authorization does not match baseline marker`）→ `:264`（`_scan_worktree`）→ `:265`（材料/declared/pin）→ `:269`（`"cumulative gate inputs"`）的既有判序。

### 3. `≤ 400` 行约束下的精确代码改动

仅原地修改 [`src/codist/supervisor_bundle.py`](../../src/codist/supervisor_bundle.py#L257-L266) 中 `BundleProducer._snapshot` 的第 `259` 行与第 `263` 行（净增 **`0` 行**，UTF-8 `splitlines()` 保持 **`400` 行**）：

```diff
--- a/src/codist/supervisor_bundle.py
+++ b/src/codist/supervisor_bundle.py
@@ -256,11 +256,11 @@
         return cls(resolved, task=task, dispatch_id=dispatch_id, run_id=run_id, baseline=RoundBaseline(resolved, doc["mode"], files, task, snap_dir=st.blob_dir(create=False)), declared=decl, max_rounds=max_rounds, gates=gates, state=st, cumulative_bundle_sha256=doc.get("cumulative_bundle_sha256"))
     def _snapshot(self, st: _state.HostBundleState, round_num: int) -> tuple[tuple[Any, ...], PublishedBundle | None, str]:
         if (auth := st._read_signed(_state_name("ca", self.task, self.dispatch_id, self.run_id), expected_schema=_CUMULATIVE_AUTH)) is None:
-            if self.cumulative_bundle_sha256 is not None: raise _err(code_bundle.STALE, "/host-state", "cumulative baseline marker requires dispatch authorization")
+            if self.cumulative_bundle_sha256 is not None or ((doc := st.load_persisted_baseline(self.task, self.dispatch_id, self.run_id)) is not None and "cumulative_bundle_sha256" in doc): raise _err(code_bundle.STALE, "/host-state", "cumulative baseline marker requires dispatch authorization")
             snap = _extract_snapshot(self.root, self.baseline, task=self.task); return snap, None, self._material_key(snap)
         _reject_if(self.root != self.baseline.root, "/root", "baseline root mismatch"); _reject_if(round_num != 1, "/round", "cumulative bundle authorization only admits round 1")
         if not isinstance(digest := auth.get("bundle_sha256"), str) or not _HEX64_RE.fullmatch(digest) or tuple(auth.get(field) for field in _CUMULATIVE_ID) != (self.task, digest, self.dispatch_id, self.run_id): raise _err(code_bundle.STALE, "/identity", "cumulative authorization does not match dispatch identity")
-        if digest != self.cumulative_bundle_sha256: raise _err(code_bundle.STALE, "/host-state", "cumulative authorization does not match baseline marker")
+        if digest != self.cumulative_bundle_sha256 or (doc := st.load_persisted_baseline(self.task, self.dispatch_id, self.run_id)) is None or doc.get("cumulative_bundle_sha256") != digest: raise _err(code_bundle.STALE, "/host-state", "cumulative authorization does not match baseline marker")
         declared, pin = _cumulative_scope(self.root, self.task); current = _scan_worktree(self.root, self.task, git_mode=self.baseline.mode == "git", baseline_files=self.baseline.files); fingerprint = _ws_fp(current)
```

---

## 测试矩阵与写集

### 1. 离线确定性测试矩阵（落 [`tests/test_supervisor_bundle.py`](../../tests/test_supervisor_bundle.py)）

| 编号 | 覆盖真值表项 | 目标测试函数与改动方式 | 精确断言（先红后绿） |
|---|---|---|---|
| **T-01** | **#04、#05、#07 + `null` 标记**（Astra r4 P1 核心回归） | 扩展 [`test_b32_missing_authorization_cannot_fall_back_on_live_or_recovered_baseline`](../../tests/test_supervisor_bundle.py#L1339-L1359) | 删除 `ca-*` 并写入 `src/new.py` 制造真实工作树 delta 后，把同身份内存未标记实例 **`other = BundleProducer(..., cumulative_bundle_sha256=None)`** 加入 `("live", prod), ("recovered", recovered), ("unmarked", other)` 循环，并覆盖 `bl-*` 标记为同值 `D`、异值 `"0"*64` 与 `None`：断言 `patch.object(supervisor_bundle, "_scan_worktree")` **0 次调用**、抛 `^E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization$`、`load_admission` 为 `None`、`load_round_claim` 为 `None`、`review_call` 0 次、磁盘原累计 `code-bundle.json` 与 `task.diff` 字节不变。 |
| **T-02** | **#11、#13、#15、#17 + `bl-*` 缺失/异身份**（第三格反例对称回归） | 扩展 [`test_b32_authorization_requires_matching_in_memory_marker`](../../tests/test_supervisor_bundle.py#L1319-L1337)（或紧邻子测试） | 保留内存侧 `marker in ("0"*64, None)` 拒绝断言；新增持久化侧对称循环：当 `ca-*` 合法在场且热 `prod` 带同值内存标记 `M = D` 时，将 `bl-*` 分别改为无标记、异值 `"0"*64`、删除 `bl-*`、改 `run_id="other"`，断言 `_scan_worktree` **0 次调用**、抛 `E_REVIEW_RECORD_STALE /host-state`、零 `adm-*`、零 `rd-*`、零评审。 |
| **T-03** | **#01 普通无授权正反例**（保留不削弱） | 保持 [`test_b32_ordinary_dispatch_without_authorization`](../../tests/test_supervisor_bundle.py#L1060-L1083) | `marked=False` 已注册普通派工无 `ca-*`：零改动报 `/changed: no real workspace changes since round baseline`；写入 `src/delta_ok.py` 后成功发布普通 delta `code-bundle.json` 与 `task.diff`，`adm-*`/`rd-*`/`rdc-*` 齐全，评审精确 1 次；无持久化 `bl-*` 的普通单测（`:382,:1477,:1812`）同样全绿。 |
| **T-04** | **#14 正式累计正例 + #19-#27 跨身份/漂移/签发入口** | 复跑 `:845`、`:1029`、`:1085`、`:1188`、`:1223`、`:1246`、`:1361`、`:1418` 及 `test_supervisor_bundle_state.py` 7 项 | 内存中预演实跑共 **28 项全部 `OK`**（含 Windows `host.key` 锁探针、跨身份 `/identity` 先于标记比较、`:1237` `"cumulative gate inputs"`、round 2/3 拒绝与冷重放 1 次评审）。 |

### 2. 精确写集与行数预算

| 文件 / 范围 | 是否允许修改 | 行数预算（UTF-8 `splitlines()`） | 说明 |
|---|---|---:|---|
| [`src/codist/supervisor_bundle.py`](../../src/codist/supervisor_bundle.py) | **是** | **`400 → 400` 行**（硬顶 `≤ 400`） | 仅原地替换 `:259`、`:263` 两行表达式，净增 `0` 行；不新增模块、不改任何 schema 常量。 |
| [`tests/test_supervisor_bundle.py`](../../tests/test_supervisor_bundle.py) | **是** | `2003 → ~2035` 行（测试无 400 行上限） | 在 `:1319-1359` 并入 `other` 缺授权回归（T-01）与持久化标记失配采纳回归（T-02），完整保留 `:1060` 普通无授权真实 delta 正例（T-03）。 |
| [`src/codist/supervisor_bundle_state.py`](../../src/codist/supervisor_bundle_state.py) | **否** | `398 → 398` 行（`0` 改动） | `load_persisted_baseline` 既有验签与身份校验已满足需求，维持 r2/r3 冻结摘要不变。 |
| [`tests/test_supervisor_bundle_state.py`](../../tests/test_supervisor_bundle_state.py) | **否** | `1155 → 1155` 行（`0` 改动） | 仅作离线回归门禁复跑（7 项全绿）。 |
| **冻结与禁止写集** | **严禁触碰** | `0` 改动 | T02 五文件（`supervisor.py`、`supervisor_authority.py`、`supervisor_resume.py`、`supervisor_wake.py`、`test_supervisor_resume.py`）、`dispatch/DRW-0059/T02/{code-bundle.json,task.diff}`、`worker.py`、`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`reviews/**`、`.codist/**` 全部零改动。 |

---

## go/no-go

**裁定建议：`GO` —— 无需开启第三轮独立调查，直接按方案 B（`supervisor_bundle.py:259,:263` 两行对称守卫 + `test_supervisor_bundle.py` 对称回归矩阵）施工并送交 astra r5 delta 终审即可收敛。**

收敛依据：
1. **状态空间已穷尽闭合**：`persisted baseline (P) × in-memory marker (M) × ca-* (A)` 的全部 27 格及 `bl-*`/`mreg-*`/`ca-*` 损坏、异身份、`null` 标记、删除回滚边界均已逐格核对；方案 B 下仅 `#01`（普通派工）与 `#14`（累计派工 round 1）放行，其余全部在工作树扫描前 `fail-closed`。
2. **对称反例一次性根除**：相比仅补 `:259` 的单侧修法，方案 B 在不增加任何文件行数（`400/400`）且不触碰 `supervisor_bundle_state.py` 的前提下，同时封死了 Astra r4 的缺授权回退 P1（#04/#07）与有授权平面的持久化标记失配第三格反例（#11/#17），消除了 r5 因对偶路径再出新 P1 的风险。
3. **兼容性与冻结边界已在仓外实证**：内存中注入方案 B 后，`tests.test_supervisor_bundle`（21 项）+ `tests.test_supervisor_bundle_state`（7 项）全部通过，T02 冻结五文件与累计 `code-bundle.json` / `task.diff` 逐字节无改动。
