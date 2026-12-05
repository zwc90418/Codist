STATUS: blocked
PROPOSE: repair

# DRW-0056 / T02 阻塞回执（R29：单一受信快照管线需要 `review_store.py` 接收/返回已读字节接口）

## 1. 结论先行

- **卡在哪个对象的哪条规则**：卡在 R29 写集约束（**不得改 `src/codist/review_store.py`**、`drawings/DRW-0056.md:432-438` T02 `declarations.writes` 未包含 `review_store.py`）与 R29 核心不变量（「一次操作一次读取」+「复用注册校验，**不要复制一套注册规则**」，见 `dispatch/DRW-0056/T02/prompt-repair-r29.md:7`、`dispatch/M10/investigation-0056-snapshot-pipeline-result.md:15,17` 及 `AGENTS.md` R3/R4）之间的硬冲突。
- **为什么必须停手申请 `repair`**：逐行核查 `src/codist/review_store.py` 全部 31 个函数后，**没有任何现有接口支持接收调用方已读的 `raw: bytes`，也没有任何接口在读取已注册文件后返回 `raw: bytes`**。
  - 若直接复用 `review_store.registered_content_hash()` / `review_store.read_registered()`，每个已注册上游材料（PRD / ARCH / 图纸投影 / 里程碑计划）都会被**至少读盘两次**（`review_store` 内部读盘并丢弃字节 + `load_snapshot` 再次读盘取展示/索引/机器事实），直接违反「一次操作一次读取」，必然打红 `test_pin_snapshot_read_once` 并保留 `astra-r28.md` P1-3 的两次读取 TOCTOU 窗口。
  - 若绕开 `review_store` 在 `review_checks.py` 内自行校验注册事实与内容哈希，必须复制 `prd` / `arch` / `drawing` / `milestones` 四类制品的完整注册校验规则（身份校验、账本与注册表交叉比对、PRD 封套 `prd_hash`+`machine` 重算、ARCH `arch_schema.parse`+`content_digest`、图纸 `drawing_hash`+`_ledger_json_hashes`、里程碑 `milestones.confirmed`+`plan_digest`+`_plan_pin_count_problem` 及 `candidate_paths` 选择），直接违反「不要复制一套注册规则」且冲击 `review_checks.py` 行数预算。
- **当前工作树**：本轮未修改任何源码、测试、图纸、账本、ARCH 或 `reviews/` 文件，仅落盘本阻塞回执；未 commit，未自发评审。

## 2. `src/codist/review_store.py` 现有接口逐项核验

| 现有接口 | 源码位置 | 读盘行为与阻塞点 |
|---|---|---|
| `registered_content_hash(root, kind, artifact_id, revision)` | `src/codist/review_store.py:559-608` | 核对身份、注册版本、账本与注册表后，无条件调用 `_verify_content`（`:733-814`，分别在 `:742`/`:765`/`:787` 读盘）、`_registered_{prd,arch,drawing}_hash`（`:377`/`:410`/`:451` 读盘）或 `_milestone_content_hash`（`:623` 读盘），**丢弃全部字节与解析结果**，仅返回 `digest: str`。 |
| `read_registered(root, kind, artifact_id, revision)` | `src/codist/review_store.py:1002-1045` | 按 `candidate_paths` 在 `:1030` 执行 `target.read_bytes()`，计算 `sha256`/`bytes_len` 后**丢弃 `data`**，仅返回 `{label, sha256, bytes_len, path}`，且不校内容哈希。 |
| `registered_upstream_pins(root, kind, artifact_id, revision)` | `src/codist/review_store.py:836-908` | 先调 `read_registered`（`:869` 第 1 次读），再 `read_text`（`:871` 第 2 次读），或读 `docs/plan.milestones.json`（`:849`），均不接收/返回 `raw`。 |
| `plan_binding(root, revision)` / `binding(...)` | `src/codist/review_store.py:1061-1142, 1264-1292` | 直接 `read_text`（`:1079`）与调 `read_registered`（`:1287`），均不接收/返回 `raw`。 |

## 3. 申请新增的精确最小接口（100% 向后兼容，净行数为负）

### 3.1 `src/codist/review_store.py` 精确接口

在 `review_store.py` 内将已重复的 `_registered_{prd,arch,drawing}_hash`（`:366-501`，136 行）与 `_verify_content`（`:733-814`，82 行）收敛为单一内部字节校验函数 `_verify_content_bytes(root, kind, artifact_id, revision, raw, digest, *, label=...)`，并开放两个最小公开接口（现有 `registered_content_hash` 与 `read_registered` 保持原签名、原返回字典、原异常码与消息口径，零破坏）：

1. **`verify_registered_bytes`**（接收调用方已读字节，零额外读盘）：
   ```python
   def verify_registered_bytes(
       root: str | Path,
       kind: str,
       artifact_id: str,
       revision: int,
       raw: bytes,
       *,
       path: str | None = None,
   ) -> str:
       """复用 review_store 唯一注册规则校验已读字节 raw，返回已核内容哈希；失败抛 StoreError。"""
   ```
   - 核对顺序与 `registered_content_hash` 完全一致：`check_identity` → `revision in registered_revisions` → `_ledger_registrations` 与 `_registry_entry` 交叉核对 → 仅对传入的 `raw` 执行四类内容校验（`prd` 封套 `prd_hash` + `prd_hash(machine)`、`arch` `arch_schema.parse` + `content_digest`、`drawing` JSON 投影 `drawing_hash` + `_ledger_json_hashes`、`milestones` `milestones.confirmed` + `plan_digest` + `_plan_pin_count_problem`）。
   - **不再读取制品正文/快照文件本身**（仅读账本与注册表元数据）。

2. **`read_registered_bytes`**（一次读盘同时完成候选路径选择、`sha256`/`bytes_len` 计算与可选注册内容校验）：
   ```python
   def read_registered_bytes(
       root: str | Path,
       kind: str,
       artifact_id: str,
       revision: int,
       *,
       verify_content: bool = False,
   ) -> dict[str, Any]:
       """按 (kind,id,rev) 仅读盘一次；返回 {label, path, sha256, bytes_len, raw[, content_hash]}。"""
   ```
   - `verify_content=True` 时，将刚读出的同一份 `raw` 直接传给 `verify_registered_bytes(..., raw=raw, path=relative)`，并在返回字典附加 `"content_hash": digest`。
   - 既有 `read_registered(...)` 直接委托 `read_registered_bytes(..., verify_content=False)` 并去掉 `"raw"` 键，所有既有调用方与测试零改动。
   - 既有 `registered_content_hash(...)` 可通过单读调用 `read_registered_bytes(..., verify_content=True)["content_hash"]`（或内部共用 `_verify_content_bytes`），消除 `review_store.py` 现有 218 行双份实现。

### 3.2 行数与 Ratchet 影响

- `src/codist/review_store.py` 现 **1293 行**，`arch/ratchet.json:182-185` 基线 **1293 行**。
- 合并 `_registered_{prd,arch,drawing}_hash`（136 行）与 `_verify_content`（82 行）并新增上述两个入口后，预计 **`review_store.py` 净减约 80–100 行（落点 ~1190–1215 ≤ 1293）**，**不需要提高 `review_store.py` 的 ratchet 基线**。
- `review_checks.py`（现 1917，预算 ≤ 1937）与 `doc_review.py`（现 477，预算 ≤ 500）得以直接复用 `review_store.read_registered_bytes` / `verify_registered_bytes`，无需复制注册规则或压行兑付预算。

### 3.3 次要关联说明（非硬阻断，供一并拍板）

- **`src/codist/review_model.py`**（已在 `drawings/DRW-0056.md:434` T02 `declarations.writes` 内，未列进 R29 prompt 写集；现 616/616）：当 `document_receipt_inputs` 对**已注册版本**做重评（`blk_rev in revisions`）时，`candidate_axes` → `_reject_rewritten`（`review_model.py:265`）会调用 `review_store.registered_content_hash`，导致对候选路径额外读一次盘（新版本草稿 `blk_rev not in revisions` 不触发）。若希望已注册候选重评路径同样满足严格单读，可顺手将 `review_model.py` 纳入下轮写集（允许 `candidate_axes(..., raw=...)` 透传给 `verify_registered_bytes`，净增 0 行）。
- **调查 §6 其余两项核查结论（均非阻塞）**：
  1. **旧策略两类收据（旧 `current` / 旧 `inherited`）**：`git show 93d35d70:src/codist/doc_review.py` 保留了 S4 前不含 `delta_policy` 的真实旧实现，可直接按旧实现生成/固定两份真实离线旧包正例，不需现场篡改新包。
  2. **历史上游原文受信 SHA**：已核对 `ledger_core.py:794-833`（`drawing.validated` 仅记录 `drawing_hash` 与投影 `json_hash`，无 `.md` 原文 SHA）与 `doc_review.py:383-388`（`exec` 当前绑定本体 `artifact`）；无受信原文 SHA 绑定的历史 `.md` 归档按契约落 `delta_missing/prior_evidence_unverifiable`，有受信原文 SHA（来自已验节点 `exec.artifact`/`snapshot`）时比对并冲突判 `stale`。若希望新生成的 S4 `exec` 同步登记上游材料 `materials` 受信 SHA 供后续链条核验，可在下轮 `doc_review.py` 写集内一并确认（向后兼容旧 `exec` 缺该字段情形）。

## 4. 可执行的下一步（需督导决策）

1. **结算写集**：将 `src/codist/review_store.py`（净增 ≤ 0，维持 ≤ 1293）纳入 DRW-0056/T02 写集（按需要同步决定是否放开已在 T02 写集内的 `src/codist/review_model.py` 透传 `raw`）。
2. **续派 R30**：解锁 `review_store.py` 后，按 §3.1 落地 `verify_registered_bytes` / `read_registered_bytes`，并一次性完成 R29 全部结构重构（`load_snapshot` + `VerifiedSnapshot` + 统一前驱复用 + 历史 `current`/`inherited` 两策略分流 + `run_document_review` 入口零派题门 + 计划冲突独立于继承项数量）与全部验收用例（19 项 + 6 组新增 + 159 关联回归 + `git diff --check` 0）。
