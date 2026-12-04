# B32 astra r3 定向独立调查：未标记 baseline 的直接签发入口（F-06）

## 结论

**推荐方案 B（同时收紧公开签发入口 `authorize_cumulative_bundle` 与采纳侧 `BundleProducer._snapshot`，净增 `0` 行、`supervisor_bundle.py` 保持 `400/400` 行）**：在签发入口强制要求 `bundle_sha256` 合法且已验签 `bl-*` 的 `cumulative_bundle_sha256` 非空并逐字等于待授权摘要，同时在 producer 采纳侧移除 `self.cumulative_bundle_sha256 is not None` 豁免以建立「签发 `ca-*` ⇔ 基线持久化标记存在 ⇔ 内存采纳实例带同值标记」双向闭环，零误伤普通派工与正式 `cs-* → wrap_execute → ca-*` 路径。

---

## 事实链

### 1. 现场核验与仓外临时目录动态复现事实

本调查在不触碰任何仓内文件与运行状态的前提下（`PYTHONDONTWRITEBYTECODE=1` + 仓外 `TemporaryDirectory`），实跑核验了现场冻结材料并动态复现了 Astra r3 仅做静态推导、未实跑的 F-06 覆写反例（`dispatch/M10/toolfix-b32/astra-r3.md:5`）：

| 核验项 | 实测结果 | 可复核位置 |
|---|---|---|
| T02 冻结累计包与五文件 | `code_bundle.verify_bundle` 通过：`code-bundle.json` `1,492 B`（SHA-256 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`），`task.diff` `110,451 B`（SHA-256 `10eeebe0b10d2bb80f12015edb702f4c104610d6a7b98ca19e7ca1ec3da09432`）；五文件哈希与施工前记录逐字节一致；当前宿主状态库中对应签名 `pub-*` 已存在且验签通过（`request_sha256=""`） | `dispatch/DRW-0059/T02/code-bundle.json:1` · `dispatch/M10/toolfix-b32/run/38-r2-t02-before.out:1-7` |
| 受审源码行数基线 | UTF-8 `splitlines()` 实测：`src/codist/supervisor_bundle.py` = **`400`** 行、`src/codist/supervisor_bundle_state.py` = **`398`** 行（均受 `LINE_LIMIT = 400` 非豁免硬顶约束） | `src/codist/supervisor_bundle.py:1-400` · `src/codist/arch_review.py:275` |
| F-06 动态反例实跑 | 沿 `tests/test_supervisor_bundle.py:1010,1046` 默认 `marked=False` 注册 `bl-*` 后直调 `authorize_cumulative_bundle`，`ca-*` 成功落盘；随后删除 `ca-*` 并写入 `src/new.py`，实测 `prod.cumulative_bundle_sha256 = None`、`recovered.cumulative_bundle_sha256 = None`，`handle_request` 未抛错，直接发布 `changed = ('src/new.py',)` 并**覆写原 `code-bundle.json` 与 `task.diff`** | `src/codist/supervisor_bundle.py:171,230-233,258-260` |

### 2. F-06 五步精确根因链

1. **未标记 baseline 注册（无 `cumulative_bundle_sha256` 落盘）**
   - 普通无 `cs-*` 派工走 `wrap_execute`（`src/codist/supervisor_bundle.py:384,388-389`）或测试/调用方走 `BundleProducer(..., cumulative_bundle_sha256=None)`（`:247`；测试辅助 `_b32_producer` 在 `tests/test_supervisor_bundle.py:1010-1015` 默认 `marked=False`）。
   - `_persist_baseline_doc`（`src/codist/supervisor_bundle.py:308`）执行 `**({"cumulative_bundle_sha256": cumulative_bundle_sha256} if cumulative_bundle_sha256 is not None else {})`；当入参为 `None` 时，`register_managed_dispatch`（`src/codist/supervisor_bundle_state.py:320-321`）签发并钉锁的 `bl-(task, dispatch_id, run_id)` **不含 `cumulative_bundle_sha256` 字段**。
2. **公开入口直接签发跳过基线标记校验**
   - `authorize_cumulative_bundle`（`src/codist/supervisor_bundle.py:167-174`）在 `:170` 调用 `BundleProducer.recover(...)` 从 `bl-*` 恢复 `producer`，得到 `producer.cumulative_bundle_sha256 is None`（`:256`）。
   - `:171` 守卫条件写为：
     `if (_staged is not None or producer.cumulative_bundle_sha256 is not None) and producer.cumulative_bundle_sha256 != bundle_sha256:`
   - 当外部或单测直接调用公开 `authorize_cumulative_bundle` 时，默认 `_staged is None`；由于 `_staged` 与 `producer.cumulative_bundle_sha256` **同时为 `None`**，左半布尔析取求值为 `False`，整条摘要核对被短路跳过，`:174` 直接签发 `ca-(task, dispatch_id, run_id)`。
   - 同时注意 `:168-171` 未对 `bundle_sha256` 做 `_HEX64_RE` 入参校验（对比 `stage_cumulative_bundle` 在 `:161` 做了校验）：若未标记基线下传入 `bundle_sha256=None`，单纯写成 `producer.cumulative_bundle_sha256 != bundle_sha256` 甚至会因 `None != None` 为 `False` 越过 `:171`，直到 `:172 → :151` 才因磁盘 manifest 哈希不等在 `/artifact` 报错而非在 `/bundle_sha256` 或 `/host-state` 拦截。
3. **授权记录 `ca-*` 丢失窗口**
   - 在宿主未进入 `lock_key_for_child` 时调用公开 `authorize_cumulative_bundle`，`_write_signed(..., pin_lock=True)`（`src/codist/supervisor_bundle_state.py:277-279`）因 `_KEY_LOCKS.get(st_dir)` 为 `None` 不会持有 Windows 只读句柄；即便曾持锁，在宿主进程退出重启后的冷恢复窗口内句柄亦已释放。一旦 `ca-*` 被清理、丢失或回滚，磁盘仅剩无标记的 `bl-*` 与 `mreg-*`。
4. **首次 admission 前发生真实工作树 delta，越过一致性检查并回退普通提取**
   - 当第 1 轮首次请求到达（`adm-*` 尚未创建）：
     - `check_round_consistency`（`src/codist/supervisor_bundle_state.py:352-356`）读取仓内已有的累计 `dispatch/<task>/code-bundle.json`，找到其宿主 `pub-*`；因累计包 `pub-*` 的 `request_sha256` 为 `""`（或属于已有完整 `adm-*` 的历史派工），`:356` 不拦截，返回 `adm = None`。
     - `BundleProducer._snapshot`（`src/codist/supervisor_bundle.py:258-260`）读取 `ca-*` 得 `None`；`:259` 检查 `if self.cumulative_bundle_sha256 is not None:` 为 **`False`**，遂直接落入 `:260` `_extract_snapshot(self.root, self.baseline, task=self.task)`，将新增/修改文件当作普通派工增量提取并返回 `(snap, adopted=None, mkey)`。
5. **普通发布分支原子覆写冻结累计 `code-bundle.json` 与 `task.diff`**
   - `_produce_with_key`（`src/codist/supervisor_bundle.py:280-289`）在快照门禁退 `0` 后写入新 `adm-*`，并以 `_adopted=None` 调用 `publish_bundle`（`:288`）。
   - `publish_bundle`（`:230-233`）执行 `_write_pinned_file(..., DIFF_FILENAME, diff_bytes)` 与 `_write_pinned_file(..., BUNDLE_FILENAME, bundle_bytes)`，**直接覆盖原冻结累计 `task.diff` 与 `code-bundle.json`**，使先前累计评审绑定的全部改动退出本轮受审范围。

### 3. 热 producer 与 recover producer 行为区分

| 维度 | 热 `BundleProducer`（内存存活实例） | `recover` `BundleProducer`（从 `bl-*` 恢复实例） |
|---|---|---|
| **标记来源** | 构造入参 `BundleProducer(..., cumulative_bundle_sha256=...)`（`src/codist/supervisor_bundle.py:247-249`）。公开 `authorize_cumulative_bundle`（`:170`）只在函数局部临时调用 `recover`，**绝不会回写调用方持有的热实例或 `_ACTIVE_PRODUCERS`**。 | `BundleProducer.recover`（`:251-256`）读取签名 `bl-*` 的 `doc.get("cumulative_bundle_sha256")`。`bl-*` 未写入该键时恢复值恒为 `None`。 |
| **直调 `handle_request` / `produce`（`ca-*` 丢失 + 真实 delta）** | **直接回退并覆写原累计包**：`self.cumulative_bundle_sha256 is None` 跳过 `:259`，经 `:260 → :288 → :230-233` 覆写 `code-bundle.json` 与 `task.diff`。 | **同样直接回退并覆写原累计包**：`recovered.handle_request` / `recovered.produce` 不经 `HostReview` 冷桥门禁，跳过 `:259` 后同样覆写 `code-bundle.json` 与 `task.diff`。 |
| **经 `HostReview` 桥接线程调用（`_wrapped_run` / `_cold_replay_proc`）** | `_ACTIVE_PRODUCERS.get(key)` 命中热实例（`cold = False`，`:357-358`），进入 `:369` `producer._produce_with_key(admitted)` → **直接触发回退并覆写**。 | `_ACTIVE_PRODUCERS.get(key)` 未命中（`cold = True`，`:358`）：若尚未写 `rd-*`（`existing is None`），`:366` / `:320` 因冷桥禁新开轮提前拒绝；若 `rd-*` 与 `adm-*` 已落盘，`:277` 因 `mkey != prior["material_key"]` 拒 `STALE`。但模块级公开 `BundleProducer.recover(...).handle_request/produce` 无此挡板。 |
| **内存与磁盘分裂场景（仅方案 A 存在、方案 B 根除）** | 若磁盘 `bl-*` 带标记而某调用方用默认 `cumulative_bundle_sha256=None` 构造了同身份热实例：方案 A 下 `ca-*` 在场时 `:263` 放行该无标记热实例采纳，一旦 `ca-*` 在首次 admission 前丢失则该热实例仍会回退普通 delta；**方案 B 在 `:263` 直接拒绝无标记热实例采纳 `ca-*`**。 | 从带标记 `bl-*` 恢复的实例必带标记；若 `bl-*` 未带标记，方案 A 与方案 B 均在 `:171` 阻止 `ca-*` 创建。 |

### 4. 对 Astra r3 最小修法建议的独立评估（任务 2）

1. **是否误伤正常普通派工？——零误伤。**
   - 普通代码派工在 `wrap_execute`（`src/codist/supervisor_bundle.py:384,388-389,392`）中 `staged is None`，全程**不调用** `authorize_cumulative_bundle`；执行自审时 `ca-*` 不存在且 `self.cumulative_bundle_sha256 is None`，`:258-260` 原样走 `_extract_snapshot`。
2. **是否误伤正式 `cs-* → wrap_execute → ca-*` 路径？——零误伤。**
   - `stage_cumulative_bundle`（`:159-165`）先校验 64 位小写 hex `bundle_sha256` 并签发 `cs-(task, head)`；`wrap_execute`（`:384-389`）读取并核验 `staged`，把非空 `digest = staged["bundle_sha256"]` 同时注入热 `producer`（`:388`）与持久化签名 `bl-*`（`:389`）；随后 `_wrapped`（`:391-395`）才在 `lock_key_for_child` 内调用 `authorize_cumulative_bundle(..., bundle_sha256=digest, _staged=staged)`。此时 `:170` 从 `bl-*` 恢复的 `producer.cumulative_bundle_sha256` 恒等于 `digest`。
3. **仅按 Astra 建议只改签发入口（方案 A）是否完全足够？——对持久化闭环足够，但存在两处纵深防御缺口，升级为方案 B 零行数代价即可彻底封死：**
   - **缺口 ①（入参 `None` 边界）**：`authorize_cumulative_bundle` 未像 `stage_cumulative_bundle:161` 那样先验 `_HEX64_RE.fullmatch(bundle_sha256)`；若未标记基线遇 `bundle_sha256=None`，仅写 `producer.cumulative_bundle_sha256 != bundle_sha256` 会令 `None != None` 为假而漏过 `:171`。必须显式要求 `bundle_sha256` 匹配 `_HEX64_RE` 且 `producer.cumulative_bundle_sha256 is not None`。
   - **缺口 ②（采纳侧 `:263` 单向豁免）**：`BundleProducer._snapshot` 在 `:259` 要求「有标记必有 `ca-*`」，却在 `:263` 写 `if self.cumulative_bundle_sha256 is not None and digest != self.cumulative_bundle_sha256:`，允许「有 `ca-*` 但内存 producer 无标记」。删去 `self.cumulative_bundle_sha256 is not None and`（方案 B）可将单向蕴含收紧为双向充要不变式（遵循 `AGENTS.md` R3/R15），且代码反而更短。

---

## 入口审计

排查全仓 `src/` 与 `tests/`，唯一生成有效签名 `ca-*` 的生产代码位置是 `authorize_cumulative_bundle`（`src/codist/supervisor_bundle.py:174`）。对同一不变量族全部关联入口逐项审计如下：

| 入口 | 代码位置 | 现行行为与能否产生/采纳「无标记 `ca-*`」 | 裁决（go/no-go） |
|---|---|---|---|
| **1. 公开直接签发 `authorize_cumulative_bundle(..., _staged=None)`** | `src/codist/supervisor_bundle.py:167-174` | **能产生无标记 `ca-*`（F-06 根因）**：当 `_staged is None` 且 `bl-*` 无 `cumulative_bundle_sha256` 时，`:171` 跳过摘要核对并写入 `ca-*`；且未前置校验 `bundle_sha256` 的 64-hex 格式。 | **NO-GO（必须修改）** |
| **2. 采纳侧校验 `BundleProducer._snapshot`** | `src/codist/supervisor_bundle.py:257-266` | 不创建 `ca-*`，但 `:263` 对 `self.cumulative_bundle_sha256 is None` 放行采纳，造成内存未标记实例与磁盘 `ca-*` 的分裂窗口。 | **NO-GO（方案 B 一并收紧，净 0 行）** |
| **3. 构造器 `BundleProducer.__init__`** | `src/codist/supervisor_bundle.py:247-249` | 不写 `HostBundleState`、不能单独产生 `ca-*`（未调 `register_managed_dispatch` 时 `authorize_cumulative_bundle` 在 `:170` 抛 `E_FIELD_MISSING`）；传入非空标记时 `:249` 已强制校验 `_HEX64_RE`。配合 `:171` 与 `:263` 收紧后，构造器传 `marked` 或 `None` 均无法产生或采纳无标记 `ca-*`。 | **GO（无需修改）** |
| **4. 持久化恢复 `BundleProducer.recover` + `load_persisted_baseline` + `register_managed_dispatch`** | `src/codist/supervisor_bundle.py:251-256,308` · `src/codist/supervisor_bundle_state.py:314-327` | 只读恢复 HMAC 验签后的 `mreg-*` 与 `bl-*`；`:254` 已显式拒绝 `"cumulative_bundle_sha256": null` 篡改，`:249` 拒绝非 64-hex 标记；`register_managed_dispatch` 使用 `exclusive=True` + `mreg-*` 幂等短路（`:316,321`），不可将已标记 `bl-*` 降级覆写为未标记。 | **GO（无需修改）** |
| **5. 正式预授权与执行包装 `stage_cumulative_bundle` + `wrap_execute/_wrapped`** | `src/codist/supervisor_bundle.py:159-165,378-400` | `staged is None` 时不调 `authorize_cumulative_bundle`；`staged is not None` 时先验 `_stage_body` 一致性（`:386`），将同一 `digest` 同步写入热 `producer`（`:388`）与签名 `bl-*`（`:389`），再在 `lock_key_for_child` 内校验活跃派工与 `requested.prev_hash == head` 后签发 `ca-*` 并删除 `cs-*`（`:391-395`）。不可能产生无标记 `ca-*`。 | **GO（无需修改）** |
| **6. 测试辅助入口 `_b32_producer` / `_b32_register` / `_b32_authorize`** | `tests/test_supervisor_bundle.py:837-840,1010-1027` | `_b32_producer`（`:1010`）默认 `marked=False`，导致 `:1032/:1047`、`:1097/:1114`、`:1120`、`:1138`、`:1155`、`:1158`、`:1174`、`:1194`、`:1346` 共 9 处累计授权构造使用未标记基线，直接掩盖了 F-06。 | **NO-GO（必须修改测试夹具与用例）** |

---

## 最小修复设计

### 1. 候选方案对比（任务 4）

| 方案 | 具体做法 | 安全性与不变量闭合度 | 行数与影响面 | 结论 |
|---|---|---|---|---|
| **方案 A**：只收紧公开签发入口 | 仅改 `authorize_cumulative_bundle`（`:169,:171`），要求已验签 `bl-*` 的标记非空且等于 `bundle_sha256`。 | 阻断持久化路径产生无标记 `ca-*`；但保留 `:263` 对内存未标记 `BundleProducer(..., cumulative_bundle_sha256=None)` 采纳 `ca-*` 的豁免，未形成 producer/consumer 双向对称契约。 | `supervisor_bundle.py` `400 → 400` 行；需同步更新 `test_supervisor_bundle.py` 中默认 `marked=False` 的签发用例。 | 可过单点缺陷，但边界不如 B 严密 |
| **方案 B（推荐）**：签发入口 + producer 采纳侧双向强制标记 | 在方案 A 基础上，同时将 `BundleProducer._snapshot`（`:263`）从 `if self.cumulative_bundle_sha256 is not None and digest != self.cumulative_bundle_sha256:` 收紧为 `if digest != self.cumulative_bundle_sha256:`。 | **完全闭合**：① 无标记 `bl-*` 绝不能签发 `ca-*`；② 无标记 `BundleProducer` 实例绝不能采纳任何 `ca-*`；③ 任何可采纳累计包的实例（热或冷）必带 `cumulative_bundle_sha256 == digest`，一旦 `ca-*` 丢失必在 `:259` `fail-closed`；④ `:262` 身份核对位于 `:263` 之前，跨身份复制 `ca-*` 到普通无标记派工仍精确报 `/identity` 不符。 | `supervisor_bundle.py` **`400 → 400` 行（净增 0 行，单行字符更短）**；零触碰 `supervisor_bundle_state.py`、T02 五文件或任何 schema。 | **最优推荐** |
| **方案 C1**：删除/私有化 `authorize_cumulative_bundle`，仅允许 `_staged` 内部调用 | 非 `_staged` 调用一律拒绝。 | 闭合，但违反 `design.md` §3.2 公开派工级授权契约，破坏 `:889` 外部子进程锁探测与 7 组派工级细粒度单测接缝，导致测试大规模重写。 | 源码 ~400 行，测试改动面过大。 | 不推荐 |
| **方案 C2**：`authorize_cumulative_bundle` 对未标记 `bl-*` 事后回写补打标记 | 签发 `ca-*` 时以 `exclusive=False` 重写 `bl-*` 并同步修改 `_ACTIVE_PRODUCERS`。 | **架构冲突（不可行）**：`_wrapped`（`:391`）已通过 `_win_pin_readonly_file`（`share=0x01`）将 `bl-*` 只读钉死，Windows 下 `os.replace` 重写 `bl-*` 必触发 `PermissionError`；且破坏基线一次提交不可变性（`AGENTS.md` R7/R11）并引入半写崩溃窗口。 | 超出 `400` 行硬顶。 | 否决（NO-GO） |
| **方案 C3**：签发 `ca-*` 时另写独立永久标记文件 `cm-*` | 在 `state_dir` 新增 `cm-(task, did, rid)`。 | **无效冗余**：与 `ca-*` 同处一个目录与创建时点，面临完全相同的未钉锁删除/丢失故障域，且额外消耗 `_MAX_LOCKED_FILES = 64` 句柄槽位。 | 超出 `400` 行硬顶且新增私有记录格式。 | 否决（NO-GO） |

### 2. 精确函数改动、守卫条件与错误码/路径

仅修改 `src/codist/supervisor_bundle.py` 两处函数（共 3 行原地替换，行号与总行数 `400` 完全不变）：

1. **`authorize_cumulative_bundle`（`src/codist/supervisor_bundle.py:169-171`）**
   - **`:169` 入参校验补齐 `bundle_sha256` 格式（与 `stage_cumulative_bundle:161` 对齐）**：
     ```python
     if not all(isinstance(value, str) and value.strip() for value in (dispatch_id, run_id)): raise _err("E_FIELD_OUT_OF_RANGE", "/identity", "valid dispatch_id and run_id required")
     ```
     原地扩展为同单行：
     ```python
     if not all(isinstance(value, str) and value.strip() for value in (dispatch_id, run_id)): raise _err("E_FIELD_OUT_OF_RANGE", "/identity", "valid dispatch_id and run_id required")
     ```
     并在同语句后串联 `; _reject_if(not isinstance(bundle_sha256, str) or not _HEX64_RE.fullmatch(bundle_sha256), "/bundle_sha256", "expected 64 lowercase hex characters")`（非法摘要报 `E_FIELD_OUT_OF_RANGE`，路径 `"/bundle_sha256"`）。
   - **`:170` 保持不变**：缺失已提交 `mreg-*` / `bl-*` 仍报 `E_FIELD_MISSING`（路径 `"/host-state"`，`"missing persisted baseline for cumulative authorization"`）。
   - **`:171` 基线持久标记强校验（在 `:172` 扫描与 `:174` 写 `ca-*` 之前）**：
     将：
     ```python
     if (_staged is not None or producer.cumulative_bundle_sha256 is not None) and producer.cumulative_bundle_sha256 != bundle_sha256: raise _err(code_bundle.STALE, "/host-state", "cumulative digest does not match baseline marker")
     ```
     替换为：
     ```python
     if producer.cumulative_bundle_sha256 is None or producer.cumulative_bundle_sha256 != bundle_sha256: raise _err(code_bundle.STALE, "/host-state", "cumulative digest does not match baseline marker")
     ```
     - **错误码 / 路径 / 消息**：`E_REVIEW_RECORD_STALE` / `"/host-state"` / `"cumulative digest does not match baseline marker"`。
     - **前置副作用保证**：在 `_cumulative_events`、`_stage_body` 与 `_write_cumulative(st, _state_name("ca", ...))` 之前抛出，磁盘**零 `ca-*` 落地**。

2. **`BundleProducer._snapshot`（`src/codist/supervisor_bundle.py:263`）**
   - 将：
     ```python
     if self.cumulative_bundle_sha256 is not None and digest != self.cumulative_bundle_sha256: raise _err(code_bundle.STALE, "/host-state", "cumulative authorization does not match baseline marker")
     ```
     替换为：
     ```python
     if digest != self.cumulative_bundle_sha256: raise _err(code_bundle.STALE, "/host-state", "cumulative authorization does not match baseline marker")
     ```
     - 因 `:262` 已确证 `digest` 为 64 位小写 hex 字符串且匹配 `_CUMULATIVE_ID = ("task", "bundle_sha256", "dispatch_id", "run_id")`，当 `self.cumulative_bundle_sha256` 为 `None` 或异值时，`digest != self.cumulative_bundle_sha256` 恒为 `True`。
     - **错误码 / 路径 / 消息**：`E_REVIEW_RECORD_STALE` / `"/host-state"` / `"cumulative authorization does not match baseline marker"`。

### 3. 调用时序与状态不变式

1. **基线不可变绑定不变式**：派工类型（普通 delta 派工 `M = None` vs 累计采纳派工 `M = D ∈ Hex64`）在拍基线并提交 `bl-(task, dispatch_id, run_id)` + `mreg-(task, dispatch_id, run_id)` 时一次性确定，运行期不可升降级。
2. **签发前置不变式**：`authorize_cumulative_bundle` 成功落盘 `ca-(task, dispatch_id, run_id)` 的必要条件为已验签 `bl-(task, dispatch_id, run_id)` 存在且 `bl.cumulative_bundle_sha256 == D == ca.bundle_sha256`。
3. **采纳双向不变式**：对任意（热或 `recover`）`BundleProducer` 实例 $P$：
   - 若 $P.\text{cumulative\_bundle\_sha256} = \text{None}$：$P$ 永不可签发 `ca-*`（`:171`），即使外部植入同身份 `ca-*` 也永不可采纳（`:263`）；无 `ca-*` 时正常执行普通 delta 提取与发布（`:260`）。
   - 若 $P.\text{cumulative\_bundle\_sha256} = D \in \text{Hex64}$：有匹配 `ca-(D)` 且零漂移时仅允许 round 1 采纳（`:261-266`）；一旦 `ca-*` 缺失，无论工作树是零改动还是出现真实 delta，均在 `:259` 立即抛 `E_REVIEW_RECORD_STALE` 终止，绝不进入 `:260` `_extract_snapshot` 或 `:230` 普通覆写。

---

## 测试矩阵

全部作为离线确定性测试落入 `tests/test_supervisor_bundle.py`（禁外网 socket，不跑全仓套件）。首先将 `_b32_producer`（`:1010`）调整为显式区分两类派工生命周期（累计派工传 `marked=True`，普通派工传 `marked=False`，不再把同一个未标记 `(did, rid)` 先当普通派工再原地转累计派工），并执行下表完整矩阵：

| 编号 | 覆盖场景（对应调查任务 6 必含项） | 构造步骤与精确断言 | 落点位置 |
|---|---|---|---|
| **M-01** | **未标记 baseline 直接签发在创建 `ca-*` 前拒绝（F-06 核心红转绿）** | ① 构造普通未标记 `plain`（`marked=False`），调 `_b32_register(st, plain)` 落盘无标记 `bl-*`；② 调 `_b32_authorize(root, pub, did=plain.dispatch_id, rid=plain.run_id)`，断言抛 `BundleError`（`code == E_REVIEW_RECORD_STALE`、`path == "/host-state"`、匹配 `"cumulative digest does not match baseline marker"`），且 **`_b32_record(st, ...).exists()` 为 `False`**；③ 额外测 `bundle_sha256=None` / `"invalid"` 抛 `E_FIELD_OUT_OF_RANGE`（`path == "/bundle_sha256"`），以及带标记 `bl-*` 传入异值 64-hex 摘要抛 `E_REVIEW_RECORD_STALE` 且 `ca-*` 未创建。 | `tests/test_supervisor_bundle.py`（重构 `test_b32_no_authorization_and_cross_identity` 前段） |
| **M-02** | **已标记 baseline 直接签发正例通过** | 构造 `prod`（`marked=True`）：① 未注册 `bl-*` 前调 `authorize` 仍抛 `E_FIELD_MISSING`（`missing persisted baseline`）；② `_b32_register(st, prod)` 后调 `authorize()` 成功创建 `ca-*`，重复同参调用字节幂等，工作树改动后重调抛 `conflicting cumulative record`；③ 恢复工作树后 `prod.handle_request` 采纳原累计包 `pub` 完成 round 1 评审（调用 1 次，`rdc-*` 为 `completed`）。 | `tests/test_supervisor_bundle.py:1041-1087` |
| **M-03** | **正式 `cs-* → wrap_execute → ca` 路径不回归** | `stage_cumulative_bundle` → `WakeService.tick` → `start_dispatch` → `wrap_execute` → `_wrapped` 持锁签发 `ca-*`、清理 `cs-*`、钉锁 `pub-*`；Windows 独立子进程探针验证 `host.key` `winerr=32`、外部签发 `E_REVIEW_RECORD_STALE`、`pub-*` 写打开 `PermissionError`；独立纯转发进程搬运请求字节并恢复报告继承 ACL；断言 `bl-*` 含 `cumulative_bundle_sha256`、`worker_receipt.artifact.hash == pub.binding.sha256`、冷 `recover` 与冷 `HostReview` 重放累计评审仍为 1 次。 | `tests/test_supervisor_bundle.py:845-1008`（`test_b32_managed_zero_delta_review_and_worker_receipt`，已实跑模拟通过） |
| **M-04** | **删除 `ca-*` 后真实 delta 在热/冷 producer 均拒绝 + 未标记热实例禁采纳 `ca-*`** | ① `marked=True` 注册并签发 `ca-*` 后删除 `ca-*`，写入 `src/new.py` 制造真实 delta：对**热 `prod`** 与 **`BundleProducer.recover(...)` 冷实例**分别调 `handle_request`，均抛 `E_REVIEW_RECORD_STALE`（`cumulative baseline marker requires dispatch authorization`），无 `adm-*`/`rd-*`、评审 0 次、磁盘原累计 `code-bundle.json` 与 `task.diff` 字节不变；② **方案 B 新增断言**：磁盘已有合法 `ca-*`（由 `marked=True` 的 `bl-*` 签发）时，用 `BundleProducer(..., cumulative_bundle_sha256=None)` 构造同 `(task, did, rid)` 的未标记内存实例调 `handle_request`，在 `:263` 抛 `E_REVIEW_RECORD_STALE`（`cumulative authorization does not match baseline marker`），无 `adm-*`、评审 0 次。 | `tests/test_supervisor_bundle.py:1265-1285`（扩展 `test_b32_missing_authorization_cannot_fall_back_on_live_or_recovered_baseline`） |
| **M-05** | **普通无授权真实 delta 仍可发布（不误伤普通派工）** | 对普通未标记 `plain`（`marked=False`，已 `_b32_register`，无 `cs-*`、无 `ca-*`）：① 零改动时 `plain.handle_request` 仍抛原 `E_FIELD_OUT_OF_RANGE: /changed: no real workspace changes since round baseline`；② 在新独立沙箱（或累计断言完成后）修改 `src/thing.py` / 新增 `src/delta_ok.py`，调 `plain.handle_request` 成功构建并发布普通 delta `code-bundle.json` 与 `task.diff`，`adm-*`/`pub-*`/`rd-*`/`rdc-*` 齐全，评审调用精确 1 次。 | `tests/test_supervisor_bundle.py`（并入 `test_b32_no_authorization_and_cross_identity` + 既有普通 E2E `:640-715`） |
| **M-06** | **跨身份、重放、轮次、门禁与快照隔离不削弱** | ① 跨 `did`/`rid`/`task` 普通无标记 `other` 复制 `ca-*` 后仍命中 `:262` 抛 `cumulative authorization does not match dispatch identity`；后继标记派工 `prod_b` 未签 `ca-*` 拒 `requires dispatch authorization`、复制前序 `ca-*` 拒 `dispatch identity`、正签后通过（`:1058-1116`）；② `cs-*` 预检漂移与跨账本头重放拒绝（`:1286-1341`）；③ 累计采纳 round 2/3 拒绝与未知结果禁重跑、请求首绑（`:989-998, :1118-1132`）；④ 工作树增删改/mode/删换 manifest、配置/门禁输入漂移、预置假绿、`bl-*` 身份/摘要漂移全部拒绝（`:1134-1264, :1343-1370`）；⑤ 只读快照隔离 `PYTHONPATH` 导入（`:793-818`）。 | `tests/test_supervisor_bundle.py:793-1370`（内存中已对全部 10 个 `test_b32_*` 预演通过：`Ran 10 tests, OK`） |

---

## 写集与行数

严格遵守 T02 五文件冻结、`DRW-0059` 禁止模块、不新增模块、不改 state schema 版本常量与 `LINE_LIMIT = 400` 硬顶约束：

| 文件 | 是否改动 | 行数预算（UTF-8 `splitlines()`） | 说明 |
|---|---|---:|---|
| `src/codist/supervisor_bundle.py` | **是** | **`400 → 400` 行**（硬顶 `≤ 400`） | 仅原地修改 `:169`、`:171`、`:263` 三行守卫表达式，净增 **`0` 行**；不新增模块，不改 `_CUMULATIVE_AUTH` / `_CUMULATIVE_STAGE` / `BASELINE_SCHEMA` 等任何 schema 常量。 |
| `tests/test_supervisor_bundle.py` | **是** | `1928 → ~1955` 行（测试文件无 400 行限制） | 修正 `_b32_producer` 默认 `marked=True`，拆分 `test_b32_no_authorization_and_cross_identity` 中普通无标记派工与累计带标记派工，补齐 M-01 / M-04（内存无标记实例禁采纳）/ M-05（普通无授权真实 delta 正常发布）断言。 |
| `src/codist/supervisor_bundle_state.py` | **否** | `398 → 398` 行（`0` 改动） | `host_key` 锁临界区与 `load_persisted_baseline`、`register_managed_dispatch` 已在 r2 闭合且通过 Astra r3 核验，无需再动。 |
| `tests/test_supervisor_bundle_state.py` | **否** | `0` 改动（仅复跑回归验证） | 保持 7 项离线用例全绿。 |
| **禁止写集核对** | **严禁触碰** | `0` 改动 | T02 冻结五文件（`supervisor.py`、`supervisor_authority.py`、`supervisor_resume.py`、`supervisor_wake.py`、`test_supervisor_resume.py`）、`dispatch/DRW-0059/T02/code-bundle.json` 与 `task.diff`、`worker.py`、图纸、账本、注册表、`.codist/`、`reviews/` 全部零改动。 |

---

## go/no-go

**裁定建议：`GO`（按方案 B 完成两文件最小补丁与离线门禁后，可直接送交 Astra r4 delta 终审；终审通过后可恢复官方受管 T02 证据收尾，无需手造任何收据或账本事件）。**

恢复 Astra r4 终审与官方 T02 证据收尾前，须按序满足以下 **5 项精确前置条件**：

1. **B32 r3 最小补丁与四项离线门禁全绿**：
   - 完成 `src/codist/supervisor_bundle.py`（`:169,:171,:263`）与 `tests/test_supervisor_bundle.py` 修改，保存先红后绿原始输出至 `dispatch/M10/toolfix-b32/run/`：
     - `python -X utf8 -m unittest tests.test_supervisor_bundle -v` 退出 `0`；
     - `python -X utf8 -m unittest tests.test_supervisor_bundle_state -v` 退出 `0`；
     - UTF-8 `splitlines()` 核对 `supervisor_bundle.py <= 400`、`supervisor_bundle_state.py <= 400`；
     - `python -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出 `0`；
     - `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')` 核实 T02 五文件及 `0e664055…` / `10eeebe0…` 逐字节未变。
2. **Astra r4 终审通过并独立提交 B32 精确写集**：
   - 将 r3→r4 增量送 `gpt-6.2-astra/high` 复审 F-06 关闭情况；注意 `astra-r3.md:21` 已指出当前共享工作区同时混有未提交的 T02 与账本改动，通过终审后须按 `design.md` §7.1 **仅精确暂存并提交 B32 允许的 4 个代码/测试文件**（`src/codist/supervisor_bundle.py`、`src/codist/supervisor_bundle_state.py`、`tests/test_supervisor_bundle.py`、`tests/test_supervisor_bundle_state.py`），不得混入 T02 五文件或 `run/`、`ledger/`。
3. **修正 `dispatch/DRW-0059/T02/task_guidance.md:15` 的过时终态指令（现场实测尚未修正）**：
   - 本班只读核实现场 `dispatch/DRW-0059/T02/task_guidance.md:15` 仍写有「`terminal 写 ready_to_accept`」。而 `worker_notifier.declared_pause` 仅接受挂起态（如 `propose_pending`），写入 `ready_to_accept` 会触发 `NotificationInputError` 阻断 `receipt.json` 与 `.done.json` 生成。须按 `design.md` §7.2 由督导调 `supervisor_preview.write_task_guidance` 修正为：**复审通过只写运行目录 `report.md`（首行 `STATUS: done`）、不创建 `terminal.json`、退出码 `0`；仅失败时写 `STATUS: blocked` + `terminal.json`（`propose_pending`）**。
4. **受管退役 `seq=1744` 已拒尝试并在新账本头执行 `stage_cumulative_bundle`**：
   - 现场实测 `ledger/current.jsonl` 当前尾事件为 `seq=1744`（`proposal.decided`，对象 `terminal:dea1288c…`，前序派工 `D-f1e67c04e7824004ac8f09c496f8670c`，尾哈希 `4a749b28ce9daede…`），且本机 `HostBundleState` 中 `DRW-0059/T02` 的签名 `pub-*`（`0e664055…`）已核实在位。
   - 按 `design.md` §7.3，由督导追加受管 `task.activated(DRW-0059/T02)` 退役旧被拒尝试后，在最新账本头调用 `supervisor_bundle.stage_cumulative_bundle(root, task="DRW-0059/T02", bundle_sha256="0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152")` 生成一次性 `cs-(task, expected_head)` 票据（注：`HostReview._index_stale_requests` 会按 `run_id` 自动忽略 `dispatch/DRW-0059/T02/` 下残留的旧 `review-request-1.json`，但起跑前清理旧桥回执可避免人工排障混淆）。
5. **启动官方督导与纯字节转发器，并在 T02 `accepted` 后立即停机**：
   - 按 `design.md` §7.4 启动官方督导与外部纯转发脚本（仅核对 `(task, dispatch_id, run_id, round=1)` 原样转发 `run/workers/<rid>/review-request-1.json → dispatch/DRW-0059/T02/review-request-1.json`，并在正式报告落盘后执行 `icacls <report> /inheritance:e` 恢复继承读权限，零接触 `host.key`）；待 T02 完成 `completed → reviewing → accepted` 后立即暂停，防止 T03 自动抢跑派工。
