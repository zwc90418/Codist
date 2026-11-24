# M8C 收敛设计：通道修复、门禁去假阳性、干跑防空转与正向冷启动闭环

> 状态：设计定稿候选（2026-11-24，基线 `milestone.closed M8` seq 411）。
> 定位：夹在已收口的 **M8**（Worker 标准入口与评审收口）与尚未开工的 **M9**（督导自动运行时）之间的**极薄质量收敛里程碑**。目标是在进入 M9 无人值守自动循环之前，用 **< 80 行生产代码净改动**彻底清掉 M8 收口夜与 `RUN11` 冷启动实证暴露的通道故障、同版假阳性、干跑自写空转与冲击锥历史快照断链，并通过 `RUN12` 跑出首份 `outcome="registered"`（`P0=0, P1=0`）的正向冷启动闭环。

---

## 0. 核心设计红线（两条铁律 + 零冲击锥原则）

1. **铁律一：`teaching.py` 状态机一字不改，绝不增加中间态**
   - `src/codist/teaching.py`（`_check_run_outcome`）要求 `outcome="registered"` 时若附 `review` 块则 `p0` 与 `p1` 必须为 `0`。这不是缺陷，而是防止「先把带 P1 硬伤的图纸锁进不可变账本、事后再补票」的最后防线。
   - **严禁**新增诸如 `registered_with_open_p1` / `pending_review` 之类的中间态。`RUN11` 卡在 `blocked` 缺的是**单向执行顺序**（「只读 `list` → 独立只读干跑 → 自评审修至 `P0/P1=0` → 督导代签 `full` 落账」），不是新状态机。
2. **铁律二：`dry-run` 防空转走极轻方案（零新事件、零新 CLI、零新错误码）**
   - 仓库内已具备完整的只读沙箱干跑落盘器 `src/codist/dry_run.py`（`run()`）与禁止写集快照审计器 `src/codist/worker.py`（`_protected()`）。
   - **严禁**为防 Worker 自写干跑记录而新建账本事件、独立 CLI 子命令或新签名表（重方案会平白引入 300+ 行代码及事件闭集/能力基线/门禁三分类全套治理税）。直接通过「扩充 `_protected()` 禁区 + 校验 `dry_run.py` 既有的 64 位完整哈希与时间头」在 ~20 行内闭环。
3. **零旧里程碑冲击锥原则**
   - `PRD-0001` 升 rev38 时**只新增 M8C 专属收敛需求，不改动 M1–M8 任何已收口 REQ/AC 的正文**。由此 `impact@2` 待对齐集合为空，无需对任何历史图纸做 `amend --reason align`。

---

## 1. 问题全集与代码级根因实证

| 编号 | 问题摘要 | 代码与现场实证 | 不修直接进 M9 的后果 |
|---|---|---|---|
| **P-1** | **生产 `agy` 适配器三处失灵 + 大提示词命令行上限隐患**<br>（`M8-AGY-ADAPTER-ARGV`） | ① `src/codist/channel_adapter.py:223` 将字符串参数 `--print` 无值置于 `--output-format` 之前，导致后续标志被当作提示词吞掉；<br>② `src/codist/channel_adapter.py:226` 写成 `*(("--sandbox",) if not request.read_only else ())`，**把只读/可写的沙箱极性写反了**；<br>③ 非交互施工模式未传工具放行参数，且未拦截 `auto-denied` / `required the "command" permission` 假绿（进程退 0 但未执行命令）；而场外临时脚本 `dispatch/M8/tools/run_worker_agy.py` 用 `--print=<prompt>` 拼参数，遇到 >32 KB 上下文会撞上 Windows `CreateProcessW` 32,767 字符上限。 | M9 督导自动调 `codist.worker` / `codist.review` 走第一优先 `agy` 通道时直接失败或假绿空转。 |
| **P-2** | **`ADR` 两位/三位编号打架触发同版 `E_ARCH_STALE` 假阳性与误导 `fix`**<br>（`M9-ARCH-STALE-ADR`） | `src/codist/drawing_schema.py:76` 强校验三位 `ADR-\d{3}`，而 `arch/ARCH-0001.md` 为两位 `ADR-01..05`；`src/codist/slice_digest.py:239` 精确匹配失败返回 `None`，使 `src/codist/drawing_arch_pin.py:396-401` 在 `pinned_revision == newest`（同为 `rev1`）时误报 `E_ARCH_STALE`，且 `src/codist/drawing_codes.py:73-76` 的 `fix` 误导为「该 ARCH 已升版，请升 revision 重钉」。 | 任何引用 ADR 的新图首轮必撞假阳性，且错误提示把 Agent 引向错误的“升版重钉”。 |
| **P-3** | **写图 Worker 可自改 `dry-run.md` / `reviews/**` 过门 + 手工顺序倒置死锁**<br>（`M9-DRYRUN-SELFWRITE` & `RUN11`） | ① `src/codist/worker.py:184-189` 的 `_protected()` 保护了 `ledger/**` 与 `REGISTRY.json`，但漏了 `dispatch/*/dry-run.md` 与 `reviews/**`；<br>② `src/codist/drawing_relations.py:295-306` 首次注册只查全文含不含 `drawing_hash` 前 8 位子串；<br>③ `RUN11` 手工派工书先跑 `full` 锁死 `rev1` 后跑自评审，查出 3 条真 P1 后被 `E_REVISION_REWRITTEN` 与仅限 `rev1` 的代签授权夹死。 | 写图 Worker 可顺手伪造干跑过门；任何先落账后评审的流程一旦遇 P1 必死锁。 |
| **P-4** | **`impact@2` 历史图纸回退漏 `scope` 导致 `drawing amend` 二次互锁**<br>（M8 收口夜 `DRW-0024` rev3 事故根因） | 当工作区把 `drawings/<id>.md` 改为候选 `rev(N+1)` 准备 `amend` 时，`src/codist/impact_cone_inputs.py:46-58` 加载被钉死的 `revN`：第 46 行因工作区文件版本已是 `N+1` 跳过；若无 `archive/<id>.revN.md`，回退读 `drawings/<id>.revN.json`（`codist/drawing-json@1`），但该 JSON 不含顶层 `"scope"` 字段，第 56 行 `has_scope(d)` 恒为 `False`，报 `missing: ["drawing:<id>.revN"]` 反过来挡死 `amend`。 | M9 期间只要触发过一次 `impact@2`，后续对锥内无归档快照的图做 `amend` 就会再次互锁。 |
| **P-5** | **三处教学与诊断细节毛刺**<br>（`RUN11` 复核 P2/P3） | ① `src/codist/drawing_codes.py:104` 与 `docs/DRAWING-CODES.md:143` 的 `E_CONFIRMATION_MISSING` 修复提示只写 `by:"operator"`，未并列有明确授权时的 `by:"supervisor"` + `capability_ref`；<br>② `docs/DRAWING-CODES.md:486` 缺 `E_TECH_SUBSET` 词法提取边界正反例；<br>③ `docs/WORKER.md` 与冷启动模板需钉死「先审后签」及完整 64 位哈希头约定。 | 代签场景易被错误示例误导；技术栈子集匹配易踩词法截断坑。 |

---

## 2. 逐项技术方案与行数水位预算

> [!IMPORTANT]
> **400 行高水位红线约束**：`src/codist/channel_adapter.py`（`400/400`）与 `src/codist/worker.py`（`400/400`）当前均处于新模块行数上限。修改这两个文件时**必须先原地压缩等量冗余行，保证修改后总行数 ≤ 400（净增 ≤ 0 行）**，严禁触发 `arch/ratchet.json` 膨胀或新增豁免债。

### 2.1 T01：修复生产 `agy` 通道适配器（`src/codist/channel_adapter.py`，当前 `400/400`，目标 `≤ 400`）

1. **参数与大输入通道修正（`_native_argv` & `execute`）**：
   - 废除把 `--print` 无值放在标志中段的错误写法，也**不采用** `--print=<全文>` 拼接命令行（防 >32 KB 提示词在 Windows 上触发命令行超长错误）；
   - 统一通过已落盘的 `stdin`（`prompt.txt`）喂入完整提示词，配合 `--input-format text --output-format stream-json --print ""`（或实测等价的尾置 `-p` + `stdin` 流），并将 `--json-schema` 写入临时目录 `spool / "schema.json"` 传文件路径，彻底释放 `argv` 长度限制；
   - 支持按配置透传 `--print-timeout <timeout>s` 与工作区 `--add-dir <root>`。
2. **沙箱与权限极性拨乱反正**：
   - 当 `request.read_only is True`（评审、只读干跑）：传 `--mode plan --sandbox`，**绝不传** `--dangerously-skip-permissions`；
   - 当 `request.read_only is False`（代码/制品草稿施工）：传 `--mode accept-edits --dangerously-skip-permissions --add-dir <root>`，**不传** `--sandbox`（安全边界由上层 `worker._protected()` 禁止写集快照兜底）。
3. **无交互权限拒绝假绿拦截（`_native_terminal`）**：
   - 扫描流式记录与输出文本，若命中无交互权限自动拒绝特征（`auto-denied` / `required the "command" permission`）或缺少绑定当前 `request_hash` 的有效结构化终态，一律判 `failed`（或 `TERMINAL_STATE_UNVERIFIABLE`），禁止因进程退出码 `0` 误放行。
4. **收尾清理**：`codist.worker` 与 `codist.review` 直接通过修复后的 `channel_adapter` 跑通 `agy` 冒烟，退役场外临时救急逻辑。

### 2.2 T02：`ADR` 编号兼容与 `E_ARCH_STALE` 诊断去假阳性（`drawing_schema.py` / `slice_digest.py` / `drawing_arch_pin.py` / `drawing_codes.py`）

1. **放开两位/三位 ADR 编号格式**：
   - `src/codist/drawing_schema.py:76` 将 `ADR_ID_PATTERN` 从 `r"ADR-\d{3}"` 调整为 `r"ADR-\d{2,3}"`（与 `prd_schema.py:56` 的 `REQ-\d{2,3}` / `AC-\d{2,3}` 口径一致，既有三位 `ADR-001` 与现行两位 `ADR-01` 均合法）。
2. **切片等价层的 ADR 编号归一化（`src/codist/slice_digest.py`，当前 `350/400`，余 50 行）**：
   - 新增 4 行辅助函数 `_norm_adr(aid)`（将 `ADR-01` 与 `ADR-001` 归一为同一整数序号键，非标准串保持原值）；
   - 在 `_arch_slice`（第 235、239、252 行）优先精确匹配 `adrs_by_id`，未命中时按归一化键唯一定位（若 ARCH 内存在同号歧义则 fail-closed 返回 `None`）。
3. **消除“同版本喊升版”的误导诊断（`drawing_arch_pin.py` + `drawing_codes.py`，0 新错误码）**：
   - 在 `src/codist/drawing_arch_pin.py:394-402`：若 `pinned_revision == newest` 且图纸订阅的 `architecture.adr` 在当前已注册 `ARCH` 中（归一化后）仍不存在，明确在错误消息中点名缺失的 `ADR` 编号并提示核对 `architecture.adr` 订阅，不再提示“升 drawing revision 重钉”；
   - 同步微调 `src/codist/drawing_codes.py:73-76` 中 `E_ARCH_STALE` 的 `fix` 文案：分列「上游 ARCH 已升版 → 升图重钉」与「同版本切片不匹配 → 核对订阅的 ADR/模块 ID 与归档快照」两种可执行修法。

### 2.3 T03：极轻方案堵死 `dry-run` 与评审目录自写空转（`worker.py` + `drawing_relations.py`）

1. **扩充 Worker 禁止写集（`src/codist/worker.py`，当前 `400/400`，目标 `≤ 400`）**：
   - 在 `_protected(root, events)`（第 184–189 行）将以下两类路径一并纳入 Worker 运行前后的受保护快照（只读/计算前记录指纹，跑完有增删改即抛既有 `BLOCK_WORKER_DENYLIST`）：
     - `dispatch/*/dry-run.md`（干跑记录只允许由 `dry_run.run()` 或督导在 Worker 派发外落盘，严禁写图/代码 Worker 自行新建或改写）；
     - `reviews/*.placeholder.json` 与已落盘的正式评审报告（Worker 调 `codist.review run` 只通过评审工具受控新增当轮报告，严禁手写 `placeholder.json` 冒充评审债过门）。
   - **依旧不设任何「允许写集」**：业务代码、测试与草稿本身保持自由写入。
2. **收紧首次注册的干跑头绑定（`src/codist/drawing_relations.py`，当前 `341/400`，余 59 行）**：
   - 在 `_check_dry_run`（第 295–306 行）：首次注册（`not _registered(block, root)`）时，不再满足于全文模糊包含 8 位哈希前缀，而是要求匹配 `dry_run.py:_format_record` 标准产出的完整 64 位 `drawing_hash: <完整64位hex>` 行与合法带时区 `at: <ISO-8601>` 行（缺失或不匹配仍报既有 `E_DRY_RUN_OPEN`，零新增错误码）；
   - 对账本已注册版本的重复校验保持 `DEC-08` 既有语义不变，确保历史已注册图纸与存量测试 100% 兼容。

### 2.4 T04：修复 `impact@2` 历史图纸回退断链与自动归档（`impact_cone_inputs.py` + `drawing.py`）

1. **补齐 `drawing-json@1` 回退时的 `scope` 派生（`src/codist/impact_cone_inputs.py`，当前 `198/400`，余 202 行）**：
   - 在 `_load_one`（第 53–59 行）回退读取已注册产物 `drawings/<id>.rev<rev>.json`（校验 `json_hash` 与账本 `drawing.validated` 一致后）时：若 JSON 自身未带顶层 `scope`，按确定性规则从其 `tasks[].traces`（`req_refs` / `ac_refs` 并集排序）补齐等价 `scope` 视图再过 `has_scope`，或优先从注册时自动归档的快照读取。
2. **注册时自动留存不可变正文快照（`src/codist/drawing.py`）**：
   - `drawing check --stage full`（及 `amend`）成功写入 `drawing.validated` 时，若 `drawings/archive/<id>.rev<rev>.md` 尚不存在，顺手原子归档当版原始字节（与 `DRW-0001` 等既有历史归档目录同构），彻底根除「改工作区 `drawings/<id>.md` 准备升 `rev(N+1)` 时丢掉 `revN` 快照」的互锁根源。

### 2.5 T05：诊断/教学毛刺修复与 `RUN12` 正向冷启动通关

1. **三处文档与提示修正**：
   - `src/codist/drawing_codes.py:104` 与 `docs/DRAWING-CODES.md:143`：`E_CONFIRMATION_MISSING` 的修复指引并列展示「本人签署 `by:"operator"`」与「获明确授权时代理签署 `by:"supervisor"` + 逐字 `capability_ref`（严禁越出授权对象与版本）」；
   - `docs/DRAWING-CODES.md:486`：补充 `E_TECH_SUBSET` 的完整字符串匹配、句首简称提取、空格后说明文字不提取三组正反例；
   - `docs/WORKER.md` 与 `skills/codist-drawing/SKILL.md`：显式固化唯一合法出图顺序——
     `① 草稿写完跑 --stage list 至 0 阻断 → ② 调只读干跑产出完整 64 位哈希绑定的 dry-run.md → ③ 注册前跑自评审/独立评审，发现 P0/P1 直接在未注册的 rev1 草稿上原地修复并复审至 P0/P1=0 → ④ 最后由督导核验签署 confirmation 并跑 --stage full 一次性落账注册`。
2. **`RUN12` 正向冷启动实验与收口证据（`docs/teaching/M8C.json`）**：
   - 基于同一 `run5-04` 起跑态建立隔离沙箱 `codist_run12`，使用修复后的 M8C HEAD 工具与教学，严格按上述四步顺序执行：
     - 验证含 `ADR` 引用时首轮 `--stage list` 不再误报 `E_ARCH_STALE`；
     - 在 `--stage full` 落账**之前**执行只读评审，将任何图纸施工判据 P1 原地消灭在 `rev1` 草稿阶段；
     - 评审达成 `P0=0, P1=0` 后再代签执行 `--stage full` 完成 `DRW-0001 rev1` 注册；
     - 产出真实合规的 `dispatch/RUN12/run.json`（`outcome: "registered"`，含完整 `review` 块且 `p0=0, p1=0`），通过未作任何妥协的 `teaching.py` 收口门完成 `milestone.closed M8C`。

### 2.6 受触及模块行数水位汇总

| 文件路径 | 当前行数 | 上限 / 棘轮基线 | M8C 净增预算 | 控制手段 |
|---|---:|---:|---:|---|
| `src/codist/channel_adapter.py` | 400 | **400**（新模块上限） | **≤ 0 行** | 合并 `_native_argv` 与 `_native_terminal` 内重复分支，等量替换 |
| `src/codist/worker.py` | 400 | **400**（新模块上限） | **≤ 0 行** | `_protected` 路径谓词合并为单表达式，净增 0 行 |
| `src/codist/drawing_relations.py` | 341 | **400**（新模块上限） | +15 行（余 44） | 原位收紧 `_check_dry_run` 头部哈希与时间戳校验 |
| `src/codist/slice_digest.py` | 350 | **400**（新模块上限） | +12 行（余 38） | 新增 `_norm_adr` 并接入 `_arch_slice` |
| `src/codist/impact_cone_inputs.py` | 198 | **400**（新模块上限） | +12 行（余 190） | `_load_one` 的 `.revN.json` 回退补 `scope` 恢复 |
| `src/codist/drawing_schema.py` | 1011 | **1011**（棘轮冻结） | **0 行** | 第 76 行字面量 `r"ADR-\d{3}"` → `r"ADR-\d{2,3}"` 原行替换 |
| `src/codist/drawing_arch_pin.py` | 713 | **713**（棘轮冻结） | **≤ 0 行** | 第 399–401 行消息分支三元表达式原地替换 |
| `src/codist/drawing_codes.py` | 746 | **746**（棘轮冻结） | **≤ 0 行** | 第 73、104 行 `Code(...)` 文案同占行更新 |
| `src/codist/drawing.py` | 1519 | **1519**（棘轮冻结） | **≤ 0 行** | 压缩相邻空行/注释后补 4 行归档写盘 |
| `src/codist/teaching.py` | 400 | **400** | **0 行（不改）** | 严守铁律一，不改状态机 |

---

## 3. 治理与立项编排（最小成本路径）

```mermaid
flowchart LR
  R["reqdiscuss 补 M8C 锚点"] --> P["PRD-0001 rev38<br/>(仅新增 REQ-170/171，零改旧条)"]
  P --> A["ARCH-0001 rev32<br/>(组件挂接 REQ-170/171，零新模块)"]
  A --> M["plan.milestones.json<br/>(插入 M8C: M8 -> M8C -> M9)"]
  M --> D["DRW-0025 rev1<br/>(T01..T05，先干跑+评审再注册)"]
  D --> X["施工 T01..T04 + RUN12 正向冷启动"]
  X --> C["closure confirm --milestone M8C"]
```

- **需求层（`PRD-0001` rev38）**：
  - `REQ-170`（归属 `M8C`）：`agy` 生产通道适配器必须经标准输入传递任意长度提示词、按 `read_only` 极性精确隔离 `--sandbox` 与写权限，并对无交互权限自动拒绝做失败关闭判定（对应 `AC-196` `cases`）。
  - `REQ-171`（归属 `M8C`）：图纸注册前隔离与无假阳性收敛——Worker 禁止写集覆盖 `dispatch/*/dry-run.md` 与 `reviews/**`，首次注册校验干跑记录完整 64 位 `drawing_hash` 头与时间先后，`ADR` 两位/三位编号在 schema 与切片层等价且同版本不误报升版，`impact@2` 在工作区图纸升版编辑期间可从已注册归档/JSON 无损加载历史基准（对应 `AC-197` `cases`）。
- **门禁与基线影响评估**：
  - **零新增账本事件类型**、**零新增 CLI 顶层入口**、**零新增阻断错误码**（全数复用既有 `BLOCK_WORKER_DENYLIST`、`E_DRY_RUN_OPEN`、`E_ARCH_STALE`、`E_CONFIRMATION_MISSING` 及通道失败终态），无需扩充门禁全码三分类表；能力基线仅随新增 REQ/AC 常规重钉。

---

## 4. 待办与遗留债处置对照表（定稿必核）

对照 `dispatch/M8/OPS-LOG.md`（§29、§30.6）、`docs/TODO.md`、`reviews/REVIEW-DEBT.json`、`arch/ratchet.json` 及 `docs/M2-INPUT-GAPS.md` / `docs/M2-EXECUTABILITY-DESIGN.md` §8 存量项，逐条明确去向：

| 待办 / 债项标识 | 来源 | 本方案处置 | 处置说明 / 理由 / 顺延目标 |
|---|---|---|---|
| `M8-AGY-ADAPTER-ARGV` | `OPS-LOG.md` §30.6 | **本设计覆盖（M8C T01 清零）** | 修复 `channel_adapter.py` 的 `--print` 传参、写反的 `--sandbox`、`auto-denied` 假绿与 >32 KB `stdin` 输入，净增 ≤0 行。 |
| `M9-ARCH-STALE-ADR` | `OPS-LOG.md` §30.6 / `RUN11` | **本设计覆盖（M8C T02 清零）** | `ADR-\d{2,3}` + `slice_digest` 序号归一化 + 同版/跨版诊断区分，消灭首轮假阳性。 |
| `M9-DRYRUN-SELFWRITE` | `OPS-LOG.md` §30.6 / `RUN11` | **本设计覆盖（M8C T03 清零）** | 采用 ~20 行极轻方案：`worker._protected` 封禁 `dry-run.md` 与 `reviews/**` + `drawing_relations` 核完整 64 位哈希头。 |
| `impact@2` 与 `amend` 互锁（`c1fd993`） | `OPS-LOG.md` §29 | **本设计覆盖（M8C T04 清零）** | `impact_cone_inputs._load_one` 回退 `.revN.json` 时恢复 `scope` 视图 + 注册时自动归档 `drawings/archive/<id>.revN.md`。 |
| `RUN11` 顺序倒置与三处教学毛刺 | `RUN11` `codex-r1/r2` | **本设计覆盖（M8C T05 清零）** | 修正缺签代签提示、`E_TECH_SUBSET` 正反例，固化「先审后签」并在 `RUN12` 跑出真 `outcome="registered"`（`p0=0, p1=0`）。 |
| 修改 `teaching.py` 增加中间态 | 本轮讨论提案排除 | **明确不做** | 放宽 `registered` 必带 `p0/p1=0` 等于给「先带病注册、事后补评审」开合法后门；用顺序约束解决，不改 `teaching.py`。 |
| 为干跑新增账本事件 / 新 CLI / 签名表 | `OPS-LOG.md` §30.6 原设想 | **明确不做** | 属过度工程（牵动事件闭集与全套基线重冻）；现成 `dry_run.py` + `worker._protected` + 64 位头校验已足够闭环。 |
| 修改 `drawing check` 的 `--stage` 默认值 | 本轮讨论备选排除 | **明确不做** | 存量测试大量依赖无参等价 `full`；走正式 `codist.worker` 时 `_protected` 已禁写 `ledger/` 与 `REGISTRY.json`，物理上已防误触。 |
| 引入「允许写集（write allowlist）」 | 历史实验红线 | **明确不做** | 历史实证允许写集会导致合法拆文件控行数、补夹具与修关联测试时大面积阻塞；只维护禁止写集。 |
| `M8-DISPATCH-CHANNEL`（DSH 会话接入） | `OPS-LOG.md` §30.6 | **顺延至 M9** | 属督导常驻运行时与本地 DSH 会话桥联调工作，随 M9 `REQ-08/11` 一并落地。 |
| `M8-PREFLIGHT-NO-REQ` | `OPS-LOG.md` §30.6 | **顺延至 M9** | `codist.next preflight` 的 4 条能力当前挂泛口径，M9 设计督导派工前检时正式立 REQ 收编或退役。 |
| `M8-DRAWING-PIN-BEHIND` / `M8-T02-DECL-MISCLASS` | `OPS-LOG.md` §30.6 | **顺延至 M9+** | 属已收口历史图纸记录瑕疵，T04 解开 `amend` 互锁后，留待对应图纸下次业务升版时顺手重钉修正。 |
| `DRW-0023 rev9` / `DRW-0024 rev1` 占位补审 | `reviews/REVIEW-DEBT.json` | **顺延（到期 `2026-12-31`）** | 已按合规 `placeholder` 入账且未到期，可在 M8C T01 修通 `agy`/`codex` 正式通道后或 M9 收口前择机补审核销。 |
| `src/codist/ownership.py` 行数拆分（1206 行） | `arch/ratchet.json` | **顺延至 M9（双锚 `M9@2027-03-31`）** | 双锚未到期，归 M9 收口前按职责边界做净减行拆分。 |
| `M7B-DRW0022-PROSE` / `M8-SUITE-RUNTIME` | `docs/TODO.md` | **顺延观察（到期 `2026-12-31`）** | 前者为非权威散文措辞；后者维持观察（M8C 仅增轻量离线单测，不拉长全量套件耗时）。 |

---

## 5. M8C 实施与收口检查单

1. [ ] **需求落锚**：在 `reqdiscuss/codist/` 追加 M8C 讨论文档（2 个需求锚点 + 1 个不做/顺延锚点），更新 `coverage.json` 与 `claims.json`。
2. [ ] **上游三连注册（零冲击锥）**：升版注册 `PRD-0001` rev38（`REQ-170/171`、`AC-196/197`）→ 注册 `ARCH-0001` rev32 → `milestones confirm` 插入 `M8C` 并重生成 `docs/plan.milestones.json` 与 `docs/PROGRESS.md`。
3. [ ] **出图且自身践行「先审后签」**：编写 `drawings/DRW-0025.md`（`T01..T05`），先跑 `--stage list` 全 0 → 跑只读干跑落 `dispatch/DRW-0025/dry-run.md` → 跑 `codist.review run --type drawing` 至 `P0/P1=0` → 最后签署跑 `--stage full` 注册并激活。
4. [ ] **施工与轮内自审（`T01`–`T04`）**：逐任务执行红绿测试、严守表格中的文件行数零超标预算、每任务经 `codist.review run --type code` 自审 `P0/P1=0` 后 `submit` 验收。
5. [ ] **教学补丁与 `RUN12` 真复跑（`T05`）**：落地三处文档修正，在干净沙箱 `codist_run12` 按「`list` → 干跑 → 自审清零 P1 → 督导代签 `full`」跑通 `DRW-0001 rev1`，生成 `outcome="registered"`（`p0=0, p1=0`）的 `dispatch/RUN12/run.json` 与 `docs/teaching/M8C.json`。
6. [ ] **M8C 收口**：12 道门禁全 0、全量单测全绿、`closure check --milestone M8C` 零缺口后执行 `closure confirm --milestone M8C`，干净移交 **M9**。

---

## 6. 督导裁定（2026-11-24 开工前；与正文冲突时以本节为准）

核验方式：读代码 + 跑对照（沙箱 `codist_run11` 的 `ARCH-0001` rev1 快照、`slice_digest.verify_upstream_pin` 三组输入）。结论：**方案主体成立，但正文有 2 处照做必翻车、1 处行数预算与功能冲突**，先按本节改口径再派工。

1. **T03 不能把 `reviews/**` 整片拉进 Worker 禁写集**（正文 §2.3-1 错）。
   `worker._verify` 对受保护路径做**整段前后快照 diff**，任何增删改都判 `BLOCK_WORKER_DENYLIST`（[worker.py:252-268](src/codist/worker.py#L252)）；而 `codist.review run` 的报告正落在 `<root>/reviews/`（[review.py:272](src/codist/review.py#L272)）。整片禁写会掐死 §5.4 自己要求的"每任务自审"。
   **改为**：只保护 `reviews/*.placeholder.json`（RUN11 的真实滥用点：手写占位冒充评审债）与已存在评审报告的不可改写；报告新增仍由 `codist.review run` 走。

2. **四步顺序必须改**（正文 §2.5-1 与 §5.3 的"先 list 到 0、再干跑"跑不通）。
   `drawing_relations` 是 `CHECK_MODULES` 成员（[drawing.py:98](src/codist/drawing.py#L98)、[drawing.py:198](src/codist/drawing.py#L198)），`--stage list` 同样执行；缺 `dispatch/<id>/dry-run.md` 直接报 block 级 `E_DRY_RUN_MISSING`（`Code.severity` 默认 `block`，[codes.py:26](src/codist/codes.py#L26)）。所以 list 永远到不了 0，RUN12 会在第 ① 步死锁——与 RUN11 同一类错误。
   **改为唯一合法顺序**：草稿定稿 → **干跑**（产出绑定本稿完整 64 位 hash 的 `dry-run.md`）→ `--stage list` 0 阻断 → 独立评审；评审要求改内容 → **重跑干跑**（hash 已变）→ 再 list → 再评审；`P0/P1=0` 后才签 `confirmation` 跑 `--stage full`。
   连带：T03-2 收紧后，`tests/change_support.write_dry_run` 必须补 `at:` 行，否则 amend/check 系列测试全红（该夹具现在只写 `drawing_hash:` 一行）。

3. **T02-3 的"点名缺失 ADR 编号"取消**。
   `drawing_arch_pin.py` 713/713 冻结，`PinVerdict` 只带 `reason`，`stale_between` 返回 `bool` 拿不到明细；点名必需增行 ⇒ 撞棘轮。
   **改为**：只改 [drawing_codes.py:73-76](src/codist/drawing_codes.py#L73) 的 `fix` 为两因文案（0 行），`E_ARCH_STALE` 的消息原样保留（已含"无法证明等价，请核对订阅和快照"）。

4. **T01 的 stdin 走 `--input-format stream-json`**（agy help 原文：`stream-json reads one NDJSON message per line from stdin`），不要赌 `--print ""` + text stdin；`--json-schema` 明确支持"path to a schema file"，写 spool 文件可行。`--print` 是带值标志，裸写会吞掉下一个 flag——与正文 §2.1-1 判断一致。

5. **`_protected` 只在 `codist.worker` 托管运行里生效**；RUN11 是手工 agy 派工，T03 对那条路径无效。REQ/AC 措辞只许宣称"托管 worker"，不许写成"任何派工方式都堵死"。

6. **立项阻塞（流程事实，不是设计缺陷）**：`REQ-170/171` 要进 `PRD-0001` rev38；按 2026-11-23 裁定，rev37 的代签是**一次性豁免**，**rev38 必须操作员首签**。故本轮先按 **R05 修复轮**（债务清零，不建里程碑、不升 PRD、不新增错误码）落地 T02–T04；M8C 里程碑是否保留、是否薄壳化为"验收 + RUN12 + 收口"，待操作员签 rev38 后再定。
