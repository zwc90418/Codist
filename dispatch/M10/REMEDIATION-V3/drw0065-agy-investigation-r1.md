# DRW-0065 多轮未收敛机制调查报告（agy 独立只读调查 r1）

> **调查身份与只读声明**：本报告由 `agy`（`gemini-4-carbon-high`）以独立只读调查 worker 口径完成。开工前置检查 `python -B -X utf8 -m codist.next --json` 已只读运行（返回 `stage="dispatch"`、`target="DRW-0064/T01"`）；`AGENTS.md`、三篇角色细则、`REMEDIATION-PLAN-V2.md`、`REMEDIATION-EXECUTION-V3.md`、`dispatch/DRW-0065/dry-run-prompt.md` 全部 **66 份强制通读材料**、全部 15 个 `.tmp/*` 脚本/测试、官方 `src/codist/*` 与 `scripts/review.py` 相关模块，以及 `dispatch/M10/REMEDIATION-V3/` 与 `dispatch/DRW-0065/` 下全部历史归档已 **100% 逐行通读完毕**。全程未修改任何仓库文件，未运行任何会写盘的测试/扫描/干跑/评审/注册/派工，未写 Git；**不声称任何缺口已修复、干跑已通过或图纸已注册**。

---

## 1. 一句话结论与把握程度

- **一句话结论**：`DRW-0065` 连续 9 次尝试（其中 6 轮自包含官方干跑 + 2 轮因手抄哈希被 runner 拒收的恢复答卷）仍未收敛，**根因不在 `T01` 的 30 行 `claims` 业务修复（第 4 次尝试后已完全稳定），而在于「验证责任错位 + 图纸与 `.tmp/` 包装器循环哈希自指 + 模型手抄 4,224 个十六进制哈希字符 + 6 节点非账本因果链漏封最后 2 条有向边（G1/G2）」构成的再生死循环**；此外本轮代码级逐行核查还提前捕获了尚未引爆的 **3 处首钉评审雷区**（`run_drw0065_review.py` 将 `.attempt1.log` 直接写进 `reviews/`、评审提示词同样要求模型手抄 66 个 SHA-256、提示词禁止额外字段却漏掉 `REQ-136` 图纸四问 `rubric`），只需解耦图纸中的可变脚本哈希、补齐 G1/G2 两条因果边收据并改用宿主实读收据装配哈希，即可在 **不改批准 bootstrap 字节、不扩 T01 生产范围** 的前提下一轮收敛。
- **把握程度**：**高把握（95%+）**。全部机制断链、行号、字节长度、SHA-256、函数契约与 9 次历史运行证据均已直接从源码、归档与运行日志逐行核实；仅实际执行耗时与外部 Codex API 通道瞬时可用性属于运行期观测项。

---

## 2. 七轮未收敛的机制根因链（含完整 9 次尝试谱系）

### 2.1 全谱系时间线：问题早已从「图纸业务缺口」转移为「自定义编排自审循环」

> 注：`dispatch/M10/status.md:4598` 与 `docs/TODO.md:1226` 按解决沙箱/超时后的“自包含官方干跑”记作第 1–6 轮（`7/8/9/3/1/7`）+ 第 7/8 轮恢复答卷（`4/2`）；任务提示词 §二按真实发生顺序记作第 1–9 次。下表将两套编号精确对齐：

| 总序（官方干跑序） | 时间 (UTC-5) | 证据源 | 实际暴露层 | 缺口与失败性质 |
|---|---|---|---|---|
| 第 1 次（预备 r1） | `07:25:25` | [drw0065-dry-run-r1-access-denied.md](dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r1-access-denied.md#L1-L21)、`defect-log.md:83` (`B48`) | 宿主沙箱配置 | Windows Codex 只读沙箱拒绝临时 `cwd`，报 3 项拒绝访问，未进入实质审图 |
| 第 2 次（预备 r2/r3） | `~07:30–08:20` | [drw0065-dry-run-r3-timeout-answer.json](dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r3-timeout-answer.json#L1-L49)、`TODO.md:1225` (`B49`) | 官方超时常量 | `worker_runtime.py:39` 硬编码 `_ROUND_LIMITS_S["code"]=120`；操作员仅授权改为 `3600`。随后 `08:27` 首跑（`drw0065-dry-run-r4-11-gaps.md:1-30`）检出签署/评审字节悖论、C-09 顺序、关图停点等初始图纸缺口 |
| 第 3 次（官方 R2） | `~09:08` | [dry-run-gap-closure.md](dispatch/DRW-0065/dry-run-gap-closure.md#L20-L31) | 图纸 + **首次引入 `.tmp` 包装器** | 8 项缺口；新建 `.tmp/register_drw0065.py` 与 `.tmp/run_drw0065_bootstrap_with_snapshot.py` **并写进图纸正文与干跑清单（机制拐点）** |
| 第 4 次（官方 R3） | `~09:26` | [dry-run-gap-closure.md](dispatch/DRW-0065/dry-run-gap-closure.md#L33-L45) | `T01` 合同收尾 + 边界 | 9 项缺口；修双 SHA 归档、裸 `T01` 属主、拆 `C-15..C-17`、`_read_state()` 只读冻结判定。**至此 `T01` 业务实现合同完全收敛，后续 5 轮 0 条 `claims` 业务缺口** |
| 第 5 次（官方 R4） | `~09:53` | [dry-run-gap-closure.md](dispatch/DRW-0065/dry-run-gap-closure.md#L47-L56)、`B50`/`B51` | `.tmp` 包装器 + 沙箱 DACL | 3 项缺口：包装器锁外 `gate_view()` / 跨实例 `E_LEDGER_BUSY`、窄窗口重试、沙箱读历史缓存 205 条 `WinError 5` |
| 第 6 次（官方 R5） | `~10:20` | [dry-run-gap-closure.md](dispatch/DRW-0065/dry-run-gap-closure.md#L57-L61)、`B52` | `.tmp/register_drw0065.py` | 1 项缺口：补首钉 `baseline` 强校验、Win32 `CreateFileW` 只读共享句柄密封与 `sys.setprofile` 禁 `_legacy` |
| 第 7 次（官方 R6） | `10:57:19` | [dry-run.md](dispatch/DRW-0065/dry-run.md#L1-L25)、[dry-run-answer.json](dispatch/DRW-0065/dry-run-answer.json#L24-L32) | 第 5/6 次新写的 `.tmp` 代码 | 7 项缺口：`ctypes` `FILETIME` 8 字节对齐错读偏移 `32/48/52`、丢弃 `LeaseStore.verify` 返回值、`importlib` 命中 `.pyc`、静态令牌字符串、`materials` 只判非空、缺 `stage=close` 自停分支 |
| 第 8 次（第 7 轮调用） | `~11:27` | [recovered_drw0065_dry_run_answer_r7.json](.tmp/recovered_drw0065_dry_run_answer_r7.json#L23-L28)、`drw0065-design-repair-r7.md` | **第 7 次补丁自身** + **手抄哈希错 2 处** + 并发写盘 | 因 2 处 SHA-256 手抄错 + 并行自测触发 `E_DRY_RUN_WROTE_REPO` 被拒；恢复答卷指出第 7 次补丁的 4 个洞（`pid` 进前置条件致跨进程重试必败、`not errors` 真值与二次读盘、干跑未绑候选全文、`upstream-evidence.json` 哈希过期） |
| 第 9 次（最近第 8 轮调用） | `~12:08` | [recovered_drw0065_dry_run_answer_r8.json](.tmp/recovered_drw0065_dry_run_answer_r8.json#L22-L25) | **第 8 次补丁漏封的 2 条时序边** + **手抄哈希错 1 处** | 因 `design-m10c-foundation.md` SHA-256 单字符手抄错（`0→2`）被拒；恢复答卷指出 **G1**（评审未绑干跑 sidecar）与 **G2**（`@3` 扫描未绑 `impact@2 r2`） |

### 2.2 五环再生根因链（回答必答问题 1：究竟是设计缺陷、测试盲区、过度工程、提示词诱导，还是验证责任放错层？）

结论：**五者同时存在且互为因果，其中「验证责任放错层」是总开关，「过度工程与双重首钉门叠加」是复杂度来源，「单点快照漏封有向时序边」是真实局部缺陷，「提示词诱导 + 测试盲区」使缺口只在昂贵的 LLM 干跑中暴露，「循环哈希绑定 + 模型手抄哈希」把每次小修放大为整轮推倒重来**：

```
[1. 契约叠加与冻结约束]
  AC-213 c6 本由 prd_revision.review_gate 核查 PRD-0001.rev54.review.json（已绿），
  但 V3 #07 又要求 DRW-0065.rev1.review.json (type=drawing) 自身也塞入 214 REQ / 240 AC；
  官方 codist.review run 拒绝超 scope 覆盖，迫使团队在 .tmp/ 手写整套评审/注册/快照/扫描包装栈。
        │
        ▼
[2. 验证责任放错层（核心根因）]
  DRW-0065.md:24-70 把 14 个 .tmp/*.py 宿主编排脚本的实现细节与可变 SHA-256 写进候选图纸正文，
  register_drw0065.py:66-81 又把 .tmp/*.py 全部塞进干跑 MATERIAL_PATHS（膨胀至 66 份 / 2.66 MB），
  使本该只验 T01 施工可执行性的 dry_run（REQ-44/144）异化为对自定义安全协议栈的形式化审计。
        │
        ▼
[3. 提示词诱导 + 单节点快照代替有向因果链（真实局部缺陷 + 测试盲区）]
  dry-run-prompt.md:5-7 显式指令 gpt-6.2-sol/high 审查字节绑定、锁内复核、跨进程重试与 sidecar；
  而 .tmp 栈只对 6 个阶段节点各自做点状哈希校验，漏封了不推进账本 seq 的两条有向边（G1、G2）；
  .tmp/test_drw0065_*.py 只测“文件被篡改”，未测“同字节旧报告/抢先扫描时序倒置”。
        │
        ▼
[4. 循环哈希自指死锁（每改 1 字节 .tmp 就作废整张图纸）]
  改 .tmp/*.py ──► DRW-0065.md:62,66 内嵌脚本 SHA-256 失效 ──► 改 DRW-0065.md
       ▲                                                              │
       └──── 全量无状态重跑干跑 ◄── 改 dry-run-prompt.md ◄── 改 upstream-evidence.json
        │
        ▼
[5. 4,224 字符十六进制手抄随机失败放大器]
  模型已耗时 20+ 分钟完成正确分析，却因手抄 66×64 位已知 SHA-256 错 1–2 个字符被 runner 直接判 exit 2 作废。
```

---

## 3. 已证实事实 / 高概率推断 / 待验证假设（逐条附精确证据位置）

### 3.1 已证实事实（100% 源码或归档实证）

1. **官方 `dry_run.py` 完全不消费 `materials_read`，且仓库写保护快照覆盖除 `.git`、`ledger`、`dispatch/DRW-0065` 外的全部仓内目录（含 `run/`）**：
   - [dry_run.py](src/codist/dry_run.py#L260-L302) 的 `_report()` 只校验 `gaps`、`task_boundaries`、`criteria_map` 三个字段；`materials_read` 完全是 `.tmp/register_drw0065.py:146-160` 自加的私有检查。
   - [dry_run.py](src/codist/dry_run.py#L185-L187) 的 `_repo_snapshot()` 仅排除 `{Path(".git"), Path("ledger"), Path("dispatch") / drawing_id}`。干跑期间任何进程（如第 8 次尝试并发运行的宿主扫描自测，或往 `run/` 写日志）只要改写仓内其余路径，必触发 `_restore_repo()` 并抛 `E_DRY_RUN_WROTE_REPO`。
2. **两次非仓库失败均为模型手抄提示词已知 64 位十六进制哈希所致，路径零差错**：
   - 第 8 次调用恢复答卷 [recovered_drw0065_dry_run_answer_r7.json](.tmp/recovered_drw0065_dry_run_answer_r7.json#L171-L173)：`src/codist/supervisor_queue.py` 抄成 `...a010012...`（真值 `...a610012...`），`docs/M2-DESIGN-REVIEW.md`（[L255-L257](.tmp/recovered_drw0065_dry_run_answer_r7.json#L255-L257)）抄成 94 字符重复串。
   - 第 9 次调用恢复答卷 [recovered_drw0065_dry_run_answer_r8.json](.tmp/recovered_drw0065_dry_run_answer_r8.json#L104-L106)：66 份路径 100% 正确，仅 `dispatch/M10/design-m10c-foundation.md` 的 SHA-256 单字符 `c0f4c3` 抄成 `c2f4c3`，被 [run_drw0065_dry_run.py](.tmp/run_drw0065_dry_run.py#L70-L75) 转成 `RawResult(2, "")` 拒绝落盘。
3. **G1 确系真实时序证据缺口（且恢复分支同样漏检）**：
   - [run_drw0065_review.py](.tmp/run_drw0065_review.py#L26-L51) 在调用 `scripts/review.py` 前后检查了 `dry-run-candidate-binding.json`，但**只把结果打印到 stdout（L62–71），未持久化任何绑定收据**。
   - [review_schema.py](src/codist/review_schema.py#L174-L185) 与 [L702-L708](src/codist/review_schema.py#L702-L708) 对 `codist/review@2` 顶层与 `input` 字段实施严格闭集校验，不能往 `DRW-0065.rev1.review.json` 塞自定义字段。
   - [register_drw0065.py](.tmp/register_drw0065.py#L500-L526) 分别独立校验 `dry_facts` 与 `REVIEW`，两者之间无哈希引用与时序比较；当候选与 66 份材料字节不变时，早于本次零缺口干跑生成的旧 `DRW-0065.rev1.review.json` 仍可通过注册检查。同时 [register_drw0065.py](.tmp/register_drw0065.py#L452-L471) 的幂等恢复函数 `matching_prior_receipt()` 也未核对 `dry_run_binding_sha256`。
4. **G2 确系真实时序证据缺口**：
   - [remediation_v3_impact_record.py](.tmp/remediation_v3_impact_record.py#L1-L120) 写 `arch/impacts/PRD-0001.rev54__ARCH-0001.rev76.r2.json` **不追加账本事件**（见 [ARCH-0001.md](arch/ARCH-0001.md#L3508)：“影响面与占位是注册产物，不进账本”），且 [worker.py](src/codist/worker.py#L35-L69) 的 `_protected()` 保护集**不包含 `arch/impacts/**`**。
   - [check_drw0065_host_scan.py](.tmp/check_drw0065_host_scan.py#L24-L54) 完全未读取或绑定 `IMPACT_R2`。因此在 `DRW-0065` 注册后（`seq=N`）、`r2` 落盘前（或 `r2` 重写前）采集的 `protected-scan-bootstrap.json`，其 `ledger.head_seq`、`repair_registration`、`_protected` 与 `_snapshot` 指纹与 `r2` 落盘后完全相同，可通过 [run_drw0065_bootstrap_with_snapshot.py](.tmp/run_drw0065_bootstrap_with_snapshot.py#L131-L206) 的全部锁内断言。
5. **官方 `AC-213 c6` 代码语义与 V3 `#07` 图纸附加门的关系已查明，且 `DRW-0065.md:26` 存在一处事实表述失真**：
   - 官方 [prd_revision.py](src/codist/prd_revision.py#L1250-L1329) 的 `review_gate()` 在首张钉新 PRD 的图纸注册时，实际检查的是 **`reviews/PRD-0001.rev54.review.json`**（该文件已存在且 `pass`：[PRD-0001.rev54.review.json](reviews/PRD-0001.rev54.review.json)）；而图纸自身的注册门 [drawing_arch_pin.py](src/codist/drawing_arch_pin.py#L586-L600) → [review_checks.py](src/codist/review_checks.py#L384-L390) 只要求 `coverage` 包含 `T01`/`REQ-212`/`AC-238`（允许超集）。
   - 官方 `codist.review run --type drawing` 不能产出 214 REQ / 240 AC 报告的**真实代码原因**是：① [doc_facts.py](src/codist/doc_facts.py#L355) + [doc_review.py](src/codist/doc_review.py#L132) + [review_checks.py](src/codist/review_checks.py#L1573) 强制 `scope == {"req_refs":["REQ-212"],"ac_refs":["AC-238"],"tasks":["T01"]}` 并拒绝任何 `scope` 外覆盖项；② [.codist/agents.json](.codist/agents.json#L9-L32) 未配置 `review.drawing` 通道组。
   - [DRW-0065.md](drawings/DRW-0065.md#L26) 写成“因旧版缺可重放 prior report”对 `rev1`（`mode=baseline`，根本无旧版，见 [review_model.py](src/codist/review_model.py#L520-L528)）属于事实性口误，若不顺手更正，后续首钉评审极易被 `gpt-6.2-astra` 判为契约陈述失实。
6. **新查出尚未引爆的 3 处首钉评审雷区（全部位于 `.tmp/*review*.py`）**：
   - **雷区 R-A（污染 `reviews/` 目录与失败残留风险）**：[run_drw0065_review.py](.tmp/run_drw0065_review.py#L36) 直接向 `scripts/review.py` 传 `--out reviews/DRW-0065.rev1.review.json`，而 [scripts/review.py](scripts/review.py#L111) 会无条件在同目录创建 `reviews/DRW-0065.rev1.review.attempt1.log`（数 MB 控制台日志直接落入受管 `reviews/` 目录！对照 PRD rev54 正确做法是先落 `dispatch/M10/REMEDIATION-V3/prd-review-r5.json` 再拷入 `reviews/`）。
   - **雷区 R-B（首钉评审同样要求模型手抄 66×64 位哈希 + 454 个 ID）**：[build_drw0065_review_prompt.py](.tmp/build_drw0065_review_prompt.py#L47-L58) 要求 `gpt-6.2-astra` 手工输出全部 66 条 `input.materials` 64 位 SHA-256 与 214 个 `REQ-*` / 240 个 `AC-*`，与干跑完全同构的转写随机失败将在评审阶段重演。
   - **雷区 R-C（提示词指令与 `REVIEWER.md` 图纸四问冲突）**：66 份必读材料中的 [REVIEWER.md](docs/roles/REVIEWER.md#L52) 与 `REQ-136`（[review_rubric.py](src/codist/review_rubric.py#L425-L448)）要求 `drawing` 评审答 `drawing-four#1–#4` 与 `ac_verdicts`，但 [build_drw0065_review_prompt.py](.tmp/build_drw0065_review_prompt.py#L34-L56) 写死“不要额外字段”且模板漏了顶层 `"rubric"`，使评审模型陷入两难。
7. **全仓关键模块行数棘轮处于 0 余量顶格状态**：
   - 核对 [ARCH-0001.md](arch/ARCH-0001.md#L688) 绑定的 `ARCH-0001.rev75.json` 与工作树实际行数：`dry_run.py` (`400/400`)、`worker_runtime.py` (`400/400`)、`supervisor_wake.py` (`400/400`)、`supervisor_adhoc.py` (`400/400`)、`worker.py` (`464/464`) 均为 **0 行余量**；`review_checks.py` (`1813/1817`) 剩 4 行、`review_record_gate.py` (`395/400`) 剩 5 行、`drawing.py` (`1674/1676`) 剩 2 行；而 `DRW-0065/T01` 目标模块 `claims_check.py` (`328/400`) 与 `claims.py` (`195/400`) 余量充足。这从硬门禁层面证实：**本轮绝不应为 DRW-0065 改动 `src/codist/` 里的干跑/评审/督导生产模块**。
8. **`reqdiscuss/codist/claims.json` 存量无列表或空白 `target`**：
   - 全文件 21,766 行、2,001 条 claims 中，1,347 条 `prd` 的 `target` 100% 精确匹配纯字符串 `^REQ-\d+$`，单元素列表 `target` 为 0 处、`targets` 键为 0 处。因此 `DRW-0065/T01` 落地后不会把任何现存合法 `claims.json` 条目判红。

### 3.2 高概率推断（有充分上下游代码与日志支撑）

1. **推断 I-1（90%+）**：在 `dry-run -> sidecar -> review -> register -> impact r2 -> host scan -> bootstrap` 共 6 条跨步骤依赖边中，除 G1（`sidecar -> review`）和 G2（`impact r2 -> host scan`）外，其余 4 条边均已由 SHA-256 嵌套或账本 `seq/prev_hash` 锁死（见 §5.1 因果完备性证明）。只要同时断开 `DRW-0065.md` 对可变 `.tmp/` 脚本哈希的硬编码引用并闭合 G1/G2，reviewer 在静态时序/绑定维度已无新的未密封有向边可打。
2. **推断 I-2（90%+）**：66 份材料逐字抄写 `4,224` 个十六进制字符在长上下文（输入已逾 20 万 tokens）下的单轮零错率显著偏低（实测最近 3 次完整输出中有 2 次因 1–2 个 hex 字符抄错失败），若不在本次一并改造干跑与首钉评审的哈希装配方式，后续干跑 + 首钉评审连续两次零手抄错误的联合成功率不足 50%。

### 3.3 待验证假设（须在获批实施后通过实跑确认）

1. **假设 H-1**：在 Windows Codex 只读沙箱（`-s read-only -C .`）内调用只读辅助脚本 `python -B -X utf8 .tmp/read_drw0065_material.py` 分批读取全部 66 份材料，其标准输出中的 `DRW0065_READ_RECEIPT` 行会被 `scripts/review.py` 完整捕获进 `%TEMP%` 下的 `.attempt1.log` 且无编码损坏（依据：[prd-review-r5.attempt1.log](dispatch/M10/REMEDIATION-V3/prd-review-r5.attempt1.log#L44-L45) 已证实沙箱内 `python -B -X utf8` 可正常执行并回写日志，实施后跑一次真实干跑即可确证）。

---

## 4. 对 G1 / G2 的最小正确修复方案（回答必答问题 3、4）

### 4.1 G1 最小正确修法：新增宿主侧 `review-binding-receipt.json` 并在注册锁内密封复核

- **路径选型结论（回答问题 3 四选一）**：
  - ❌ **不改官方 `review_record_gate.py` / `review_checks.py`**：违反“不扩大 T01 生产 scope”，且 `review_record_gate.py` 仅剩 5 行棘轮余量、`review_inputs.py`/`review.py` 在 `DRW-0064/T01` 53 条冻结面内。
  - ❌ **不塞入 `reviews/DRW-0065.rev1.review.json` 内部**：`review_schema.py:174-185,702-708` 严格拒绝未登记字段。
  - ❌ **不强改官方 `codist.review run`**：`doc_review.py:132,320` 硬拒 `T01` scope 外的 213 条 REQ / 239 条 AC，且 `.codist/agents.json` 无 `review.drawing` 组。
  - ✅ **采用「评审启动器产出 `dispatch/DRW-0065/review-binding-receipt.json` + 注册入口 `sealed_path` 同锁复核 + `registration-receipt.json` 留痕（含恢复路径核验）」**。
- **具体不变量与动作**：
  1. **防旧报告残留（[run_drw0065_review.py](.tmp/run_drw0065_review.py)）**：启动模型前，先无条件删除既有 `reviews/DRW-0065.rev1.review.json` 与 `dispatch/DRW-0065/review-binding-receipt.json`；将 `scripts/review.py --out` 指向 `%TEMP%` 临时目录（避免在 `reviews/` 下生成 `.attempt1.log` 且失败时不污染正式报告路径，符合 `REQ-209`）。
  2. **双向输入/时序锚定**：模型运行前记录 `started_at`，核对 `dry_facts = require_dry_run_binding(ROOT, candidate_raw, block)` 且 `_moment(started_at) >= _moment(dry_facts["dry_run_at"])`；模型返回后重读 `CANDIDATE`、`DRY_RUN_BINDING`、`dry-run.md`、`PROMPT` 及全部批准材料，确认零漂移；通过 `validate_review_snapshot`、`review_rubric.drawing_four` 与 `codist.review check --type drawing` 后，原子写入 `reviews/DRW-0065.rev1.review.json`，再记录 `completed_at`（`>= started_at`）并原子写入 `dispatch/DRW-0065/review-binding-receipt.json`（`schema="codist/drw0065-review-binding@1"`），同时绑定：
     - `candidate_sha256`, `candidate_bytes_len`, `drawing_hash`
     - `dry_run_md_sha256`, `dry_run_at`, `dry_run_binding_sha256`
     - `review_prompt_sha256`, `review_answer_sha256`
     - `report_path`, `report_sha256`, `report_bytes_len`, `report_at`
     - `started_at`, `completed_at`
  3. **注册锁内密封复核与崩溃恢复闭环（[register_drw0065.py](.tmp/register_drw0065.py)）**：
     - 在 `ExitStack` 内对 `dispatch/DRW-0065/review-binding-receipt.json` 同样执行 `sealed_path()` 只读共享句柄密封；
     - 校验收据内 `dry_run_binding_sha256 == dry_facts["sha256"]`、`dry_run_md_sha256 == dry_facts["dry_run_md_sha256"]`、`candidate_sha256 == sha(candidate_raw)`、`report_sha256 == sha(report_raw)`、`report_bytes_len == len(report_raw)`，以及单调时序 `_moment(dry_run_at) <= _moment(started_at) <= _moment(completed_at)`；签署后校验 `_moment(signed_block["confirmation"]["at"]) >= _moment(completed_at)`；
     - 在 `registration-receipt.json` 与 `matching_prior_receipt()` 恢复校验中同步加入 `dry_run_binding_sha256` 与 `review_binding_receipt_sha256` 相等断言，堵死恢复分支绕过；
     - 将 `dispatch/DRW-0065/review-binding-receipt.json`、`dispatch/DRW-0065/review-prompt.md`、`dispatch/DRW-0065/review-answer.json` 加入 `drawings/DRW-0065.md` 机器块 `forbidden`。

### 4.2 G2 最小正确修法：扫描入口单次读盘绑定 `impact@2 r2` + 前后双检 + 快照重放闭环

- **回答问题 4（仅在扫描记录里绑 `r2` 哈希是否足够？还需要哪些不变量？）**：
  - **仅存一个 `r2_sha256` 字符串不够！** 若只存哈希而不验 `r2` 自身的冲击锥输入、扫描期间账本/文件并发漂移及跨进程窄窗口重放，仍可能被指出“绑定了未纳入 DRW-0065 的伪 `r2`”、“扫描中途 `r2` 被替换”或“窄窗口重试漏核 `r2`”。
  - **完整最小充要条件共 5 条不变量**：
    1. **单次原始字节读取与官方三件套校验（[check_drw0065_host_scan.py](.tmp/check_drw0065_host_scan.py)）**：当目标为 bootstrap 扫描（`--require-impact-r2`，保持历史 `protected-scan-host.json` 只读兼容）时，单次读取 `IMPACT_R2` 原始字节 `r2_raw`，由此解析 JSON 并通过 `validate_v2_record_common`、`impact_cone.verify_record(ROOT, impact, events=events_before, require_head=True)` 与 `impact_cone.verify_content(ROOT, impact, events=events_before)`。
    2. **注册→`r2` 因果锚定**：要求 `repair_pin`（`DRW-0065 rev1`）非空，且 `{"kind": "drawing", "id": "DRW-0065", "rev": 1, "hash": repair_pin.drawing_hash}` 已存在于 `impact["cone"]["inputs"]`，且 `"DRW-0065" in impact["affected"]["drawings"]`（证明 `DRW-0065` 注册先于 `r2`）。
    3. **扫描窗口零并发漂移锚定（`r2`→扫描）**：在读取并验完 `events_before` + `r2_raw` **之后**执行 `capture_protection(root, events_before)`，随后立即重读 `events_after` 与 `IMPACT_R2.read_bytes()`，断言账本尾哈希与 `r2` 原始字节分毫不差（证明 `r2` 在扫描开始前已落盘且全程未变）。
    4. **`@3` 扫描记录结构化嵌入 `impact_r2`**：写入 `"impact_r2": {"path": "arch/impacts/PRD-0001.rev54__ARCH-0001.rev76.r2.json", "sha256": sha256_hex(r2_raw), "bytes_len": len(r2_raw), "revision": 2, "cone_sha256": impact["cone"]["sha256"], "drawings": impact["affected"]["drawings"]}`。
    5. **首跑与跨进程窄窗口重试双重锁内复核（[run_drw0065_bootstrap_with_snapshot.py](.tmp/run_drw0065_bootstrap_with_snapshot.py#L126-L206)）**：`load_preconditions()` 在 `adhoc state lock -> Ledger.locked()` 内单次读取 `IMPACT_R2` 原始字节，要求 `scan.get("impact_r2")` 与实时计算的 `{path, sha256, bytes_len, revision, cone_sha256, drawings}` 逐字段完全相等且 `cone.inputs` 含 `DRW-0065 rev1`，并将 `bytes_len` 与 `cone_sha256` 一并收入 `bootstrap-before.json` 的稳定 `preconditions`，使首跑与跨进程窄窗口重试（`verify_snapshot` `L290`）共用同一闭环。

---

## 5. 对材料哈希转写随机失败的结构性方案（回答必答问题 2）

### 5.1 为什么「模型逐字回显 66 份 SHA-256」是结构性缺陷？

1. **零证明力**：`dry-run-prompt.md:19-84` 与 `review-prompt.md:60` 已把全部 66 条 `{bytes_len, path, sha256}` 明文印在提示词里。模型在 JSON 答卷中输出这些哈希，只能证明**从上文复制了字符串**，根本不能证明模型调用了任何读文件命令。
2. **高随机失败率**：66 × 64 = **4,224 个无语义十六进制字符**在自回归解码中极易发生单字符替换（第 8 次错 2 处、第 9 次错 1 处），且同一颗雷原封不动埋在首钉评审 `build_drw0065_review_prompt.py:47` 的 `input.materials` 中。

### 5.2 不改生产代码的宿主级结构性替代方案：「只读分片读取回执 + 会话日志区间核验 + 宿主装配哈希」

完全复用官方 [scripts/review.py](scripts/review.py#L52-L60) 已有的 `.attempt1.log` 输出捕获与 [doc_review.py](src/codist/doc_review.py#L248-L254)（`REQ-207`/`REQ-208`）“模型答判断、宿主装哈希”原则，**零修改 `src/codist/*` 与 `scripts/review.py`**：

1. **新增约 45 行纯只读辅助脚本 `.tmp/read_drw0065_material.py`**（干跑与评审共用，`python -B -X utf8` 运行，零写盘）：
   - 支持 `--batch <path1> <path2> ...`（针对 ≤32 KB 的小文件一次读多份，大幅减少 PowerShell 启动开销并提速）与 `--path <path> --offset <byte> --limit 32768`（针对 `PRD-0001.md`、`ARCH-0001.md`、`claims.json`、`status.md`、`TODO.md`、`review_checks.py` 等大文件分段通读）。
   - 每段输出首行固定打印机器回执：`DRW0065_READ_RECEIPT {"path":"...","start":0,"end":14158,"total":14158,"sha256":"..."}`，紧随完整 UTF-8 文本片段。
2. **宿主从 `%TEMP%` 下的 `.attempt1.log` 硬核查「100% 字节区间真实通读」**：
   - `run_drw0065_dry_run.py` 与 `run_drw0065_review.py` 均将 `scripts/review.py --out` 指向 OS `%TEMP%` 临时目录（干跑执行期间绝不写仓内文件，100% 免疫 `E_DRY_RUN_WROTE_REPO`）。
   - 模型结束后，宿主截取 `.attempt1.log` 中 `\ncodex\n` 之后的真实执行输出段，解析全部 `DRW0065_READ_RECEIPT` 行，校验每份必读材料的已读字节区间并集精确覆盖 `[0, bytes_len)`（无空洞、无截断）且 `sha256` 与宿主锁定的 `manifest` 一致。任何一份漏读或只读首尾，宿主直接拒绝！
3. **模型 JSON 答卷彻底去除 64 位哈希抄写**：
   - **干跑答卷**：只输出官方三字段 `gaps`、`task_boundaries`、`criteria_map` 加纯路径数组 `materials_read: ["AGENTS.md", ...]`（第 8、9 两次实测 66 条路径准确率均为 100%）。宿主将已核验的 `read_receipts_summary` 与 66 份 `{path, bytes_len, sha256}` 写入 `dry-run-candidate-binding.json`。
   - **首钉评审答卷**：模型输出结构化评审判断 `dispatch/DRW-0065/review-answer.json`（含 `findings`、`rubric` 图纸四问 `drawing-four#1–#4` 与 `ac_verdicts` `AC-238`、`conclusion`、`brief`、`materials_read` 路径列表及 `full_prd_checked: {"prd_rev":54,"req_count":214,"ac_count":240,"tasks":["T01"]}`），**不手抄任何 64 位哈希或 454 个编号数组**；由 `.tmp/run_drw0065_review.py` 在核验 66 份材料 100% 实读回执且模型结论合法后，确定性装配 `input.artifact`、`input.pins`、`input.materials` 与 214 REQ / 240 AC `coverage`，原子生成 `reviews/DRW-0065.rev1.review.json` 与 `dispatch/DRW-0065/review-binding-receipt.json`（同时绑定原始 `review-answer.json` SHA-256）。

---

## 6. 是否应停止继续叠加 sidecar/wrapper？A / B / C 路线比较与推荐（回答必答问题 5）

### 6.1 为什么此前每加一层 wrapper 就再生新缺口？何时才能真正封顶？

此前每轮再生的根本原因有二：① `DRW-0065.md:62,66` 把可变 `.tmp/` 脚本哈希写进了图纸正文（修脚本即改图）；② 6 节点流水线（`候选/材料 → 干跑 → 评审 → 注册 → impact r2 → 宿主扫描 → bootstrap`）共有 **6 条有向因果边**，此前只封了 4 条，恰好漏了唯一两条**既不写账本、又不在官方 `_protected` 内**的跨阶段边（G1 与 G2）：

| 流水线有向边 | 当前状态 | 密封机制 |
|---|---|---|
| ① `候选 + 材料清单 → 干跑` | 已闭合 | `dry-run-candidate-binding.json` 绑候选全文/材料/`dry-run.md` |
| ② `干跑 sidecar → 首钉评审` | **未闭合（G1）** | **本方案补 `review-binding-receipt.json` 闭合** |
| ③ `干跑 + 评审 → 注册` | 已闭合 | `register_drw0065.py` Win32 句柄密封 + `drawing.validated` 事件双 SHA |
| ④ `注册 → impact@2 r2` | 已闭合 | `r2.cone.inputs` 钉死 `DRW-0065 rev1` 注册事件哈希 |
| ⑤ `impact@2 r2 → 宿主扫描` | **未闭合（G2）** | **本方案在 `@3` 扫描记录内单次读盘绑定 `impact_r2` 闭合** |
| ⑥ `宿主扫描 + r2 → bootstrap` | 已闭合 | `run_drw0065_bootstrap_with_snapshot.py` 锁内 + `@3` 快照重放 |

**结论**：不应该无限发明新概念层，但 G1 的轻量收据与 G2 在既有 `@3` 扫描记录内的字段补齐，恰是补完这 6 条边有向无环图的**最后两块拼图**；配合剥离图纸正文中的可变脚本哈希字面量，即可彻底终结再生循环。

### 6.2 A / B / C 三路线对比

| 维度 | **路线 A（推荐）：解耦收敛 + 闭合 G1/G2 + 宿主实读回执** | 路线 B：原位最小打补丁（保留手抄哈希与图纸内嵌脚本哈希） | 路线 C：废除 `.tmp` 评审/包装层，改走标准窄范围评审或改 `src/codist/*` |
|---|---|---|---|
| 核心做法 | 1) 删 `DRW-0065.md:62,66` 两个可变 `.tmp` 脚本 SHA-256 字面量（保留批准 `bootstrap` SHA）并修 `:26` `prior report` 失实表述；<br>2) 补 G1 `review-binding-receipt.json` 与 G2 `@3` 扫描 `impact_r2` 绑定；<br>3) 用 `.tmp/read_drw0065_material.py` 实读回执替代模型手抄 66×64 哈希，修复评审脚本 3 处雷区 | 仅补 G1 收据和 G2 扫描字段，继续在图纸里硬编码 `.tmp` 哈希，继续让干跑和评审模型手抄 66×64 位哈希 | **C1**：请操作员改 `#07` 口径，`DRW-0065` 只做单任务 `REQ-212` 窄评审（全量门仅靠已有 `PRD-0001.rev54.review.json`）；或 **C2**：改 `src/codist/` 把首钉门与准入收进生产代码 |
| 满足硬约束 | ✅ 批准 `bootstrap` 字节不变、`T01` 生产范围不变、不改已注册制品 | ✅ 满足硬约束 | ❌ **C2** 触碰 `DRW-0064/T01` 53 条冻结面与 0 行余量模块；⚠️ **C1** 需操作员推翻 V3 `#07` 既定双门口径且仍需修 G2 |
| 抗随机失败 | ✅ **消除 4,224 字符 hex 手抄失败**，且提供更强的真实读盘区间证据 | ❌ 干跑与首钉评审各面临一次高概率 hex 手抄拒收 | C1 减少 `coverage` 长度，但若不改干跑仍会手抄 66 哈希 |
| 再发新缺口风险 | **极低**（6 条因果边全闭合 + 消除 `:26` 表述矛盾与 `rubric` 冲突 + 破除循环哈希） | **中**（`:26` `prior report` 口误、`reviews/*.attempt1.log` 污染与缺 `rubric` 仍会被 `astra` 挑出） | C2 极高（生产改动面大）；C1 仍需保留 bootstrap 快照与 G2 修复 |

- **明确推荐**：**路线 A**（若操作员同时愿意按 C1 简化首钉图纸评审范围，也可与路线 A 无缝叠加，见 §9 待决问题 2；即使不改 `#07` 口径，路线 A 自身即可直接闭环）。

---

## 7. 文件级修复计划、测试矩阵与验证顺序（回答必答问题 6、7）

### 7.1 硬约束核对

- `.tmp/remediation_v3_bootstrap.py`：**只读不改**，保持 `15,490` bytes、SHA-256 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- `src/codist/**`、`scripts/**`、`tests/**`、`ledger/**`、`**/REGISTRY.json`、`prd/PRD-0001.md`、`arch/ARCH-0001.md`、`docs/plan.milestones.json`、`drawings/DRW-0064.md`：**零修改**（不扩大 `T01` 生产 scope，不碰 `DRW-0064/T01` 53 条冻结路径）。

### 7.2 最小文件改动清单（共 1 个候选图纸 + 10 个 `.tmp/` 脚本/测试 + 3 个派工证据生成物）

| 文件 | 具体改动 |
|---|---|
| [read_drw0065_material.py](.tmp/read_drw0065_material.py)（新增只读辅助） | 纯只读读取清单内文件（`--batch` 小文件批读 / `--path --offset --limit` 大文件分段读），首行输出 `DRW0065_READ_RECEIPT {path,start,end,total,sha256}` 供宿主从 `.attempt1.log` 核验 `[0, bytes_len)` 100% 覆盖 |
| [check_drw0065_host_scan.py](.tmp/check_drw0065_host_scan.py) | 增加 `--require-impact-r2`（`protected-scan-bootstrap.json` 必开）：单次读 `IMPACT_R2` 原始字节并跑官方 `validate_v2_record_common`/`verify_record(require_head=True)`/`verify_content`，核 `DRW-0065 rev1` 在 `cone.inputs` 内；扫描后复核账本头与 `r2` 字节未变；`@3` 记录写入 `impact_r2{path,sha256,bytes_len,revision,cone_sha256,drawings}`（**闭 G2**） |
| [run_drw0065_bootstrap_with_snapshot.py](.tmp/run_drw0065_bootstrap_with_snapshot.py) | `load_preconditions()` 在锁内单次读取 `IMPACT_R2`，强制核对 `scan["impact_r2"]` 与实时 `r2` 的 `{path,sha256,bytes_len,revision,cone_sha256,drawings}` 及 `cone.inputs` 中的 `DRW-0065 rev1` 完全相等，并写入 `bootstrap-before.json` 稳定 `preconditions`，覆盖首跑与跨进程窄窗口重试（**闭 G2**） |
| [register_drw0065.py](.tmp/register_drw0065.py) | 1) `MATERIAL_PATHS` 纳入 `.tmp/read_drw0065_material.py`；<br>2) `checked_dry_run_answer()` 改为校验纯路径集合 `materials_read` + `.attempt1.log` 全量 `[0, bytes_len)` 实读回执汇总（兼容旧 `{path,sha256}` 测试夹具）；<br>3) 新增 `REVIEW_BINDING = Path("dispatch/DRW-0065/review-binding-receipt.json")`，在 `ExitStack` 内 `sealed_path` 密封，校验其同时绑定 `dry_run_binding_sha256`、`dry_run_md_sha256`、`candidate_sha256`、`report_sha256` 与单调时间序 `dry_run_at <= started_at <= completed_at <= confirmation.at`；<br>4) `validate_review_snapshot()` 增加 `review_rubric.drawing_four(report, block, ac_refs=["AC-238"], arch=arch_block)` 校验；<br>5) `matching_prior_receipt()` 与 `registration-receipt.json` 同步绑定 `dry_run_binding_sha256` 与 `review_binding_receipt_sha256`（**闭 G1**） |
| [build_drw0065_dry_run_prompt.py](.tmp/build_drw0065_dry_run_prompt.py) | 指导模型使用 `.tmp/read_drw0065_material.py` 完成全部材料 100% 字节读取；JSON 答卷 `materials_read` 改为纯相对路径字符串数组，去除 66×64 hex 手抄 |
| [run_drw0065_dry_run.py](.tmp/run_drw0065_dry_run.py) | 从 `%TEMP%` 内的 `answer.attempt1.log` 提取并核验全部材料的 `DRW0065_READ_RECEIPT` 100% 字节区间覆盖（`dry_run.run` 运行期间零仓内写入）；`dry_run.run` 返回后在账本锁内把实读摘要与材料哈希写入 `dry-run-candidate-binding.json` |
| [build_drw0065_review_prompt.py](.tmp/build_drw0065_review_prompt.py) | 指导 `gpt-6.2-astra` 用 `.tmp/read_drw0065_material.py` 通读全部材料并核对 `dry-run-candidate-binding.json`；要求输出结构化评审答卷（含 `rubric` 图纸四问 `drawing-four#1–#4`、`ac_verdicts` `AC-238`、`findings`、`conclusion`、`brief`、`materials_read` 路径列表及 `full_prd_checked`），消除手抄 66×64 hex 与 `REVIEWER.md` 冲突 |
| [run_drw0065_review.py](.tmp/run_drw0065_review.py) | 运行前先清理旧 `reviews/DRW-0065.rev1.review.json` 与 `review-binding-receipt.json`；`scripts/review.py --out` 指向 `%TEMP%`（不污染 `reviews/`）；校验 `.attempt1.log` 100% 实读回执与零输入漂移后，保存原始答卷到 `dispatch/DRW-0065/review-answer.json`，确定性装配 `input` 与 `coverage` 原子写入 `reviews/DRW-0065.rev1.review.json`，通过 `codist.review check --type drawing` 后原子写入 `dispatch/DRW-0065/review-binding-receipt.json`（**闭 G1 + 3 处雷区**） |
| [drawings/DRW-0065.md](drawings/DRW-0065.md) | 1) `:24,:26,:66` 同步 `review-binding-receipt.json` 顺序绑定、宿主实读回执装配与 `drawing-four` 校验，修正 `:26` 中“旧版缺可重放 prior report”为真实原因（`doc_scope` 窄范围限制与未配 `review.drawing`）；<br>2) `:62,:66` 移除可变包装器 `.tmp/run_drw0065_bootstrap_with_snapshot.py` 与 `.tmp/register_drw0065.py` 的内嵌 SHA-256 字面量（**保留批准 `.tmp/remediation_v3_bootstrap.py` SHA-256**），彻底打断循环哈希自指；<br>3) `:62,:64` 同步 `@3` 宿主扫描绑定 `impact@2 r2`；<br>4) 机器块 `forbidden` 补入 `dispatch/DRW-0065/review-binding-receipt.json`、`dispatch/DRW-0065/review-prompt.md`、`dispatch/DRW-0065/review-answer.json` |
| [build_drw0065_upstream_evidence.py](.tmp/build_drw0065_upstream_evidence.py) | 在上述文件定稿后重跑一次，刷新 `dispatch/DRW-0065/upstream-evidence.json`，再生成最终 `dispatch/DRW-0065/dry-run-prompt.md`；同步更新 `dispatch/DRW-0065/dry-run-gap-closure.md` 与 `docs/TODO.md` |
| [test_drw0065_registration_review.py](.tmp/test_drw0065_registration_review.py) & [test_drw0065_bootstrap_snapshot.py](.tmp/test_drw0065_bootstrap_snapshot.py) | 补齐下述 9 组时序倒置、实读回执缺口与恢复分支离线单测 |

### 7.3 离线测试矩阵（全部在临时副本/夹具中运行，不碰真实账本）

| 测试文件 | 新增/更新用例 | 验证目标与预期拒绝码 |
|---|---|---|
| `.tmp/test_drw0065_registration_review.py` | `test_stale_review_before_latest_dry_run_rejected` | 候选与材料字节完全不变，但重跑生成新 `dry-run-candidate-binding.json` 后复用旧 `DRW-0065.rev1.review.json` → `E_REVIEW_BINDING` 拒绝（**G1 核心负例**） |
| 同上 | `test_missing_or_tampered_review_binding_receipt_rejected` | 缺失或篡改 `review-binding-receipt.json` / 时间倒置 `completed_at < dry_run_at` → `E_REVIEW_BINDING` 拒绝 |
| 同上 | `test_recovery_rejects_mismatched_dry_run_or_review_binding` | 账本已有 `drawing.validated` 时，若 `registration-receipt.json` 的 `dry_run_binding_sha256` 或 `review_binding_receipt_sha256` 不匹配 → `E_REGISTRATION_RECOVERY` 拒绝 |
| 同上 | `test_read_receipt_incomplete_byte_range_rejected` | `.attempt1.log` 漏读任一文件或大文件存在字节区间空洞（如只读前 32 KB）→ `E_DRY_RUN_BINDING` / `E_REVIEW_BINDING` 拒绝 |
| 同上 | `test_path_only_answer_with_full_read_receipts_passes` | 模型零 hex 手抄（仅传路径列表 + 完整实读回执日志）正常产出 sidecar / `@2` 报告并通过 `drawing_four` 与 `codist.review check --type drawing` |
| `.tmp/test_drw0065_bootstrap_snapshot.py` | `test_scan_captured_before_impact_r2_rejected` | `DRW-0065` 已注册但扫描记录缺 `impact_r2` 或绑的是旧 `r2` 字节 → `E_BOOTSTRAP_HOST_SCAN` 拒绝，零 `override`、零激活（**G2 核心负例**） |
| 同上 | `test_scan_rejects_impact_r2_without_drw0065_in_cone_inputs` | `r2` 未把 `DRW-0065 rev1` 纳入 `cone.inputs` → `check_drw0065_host_scan --require-impact-r2` 与包装器双端拒绝 |
| 同上 | `test_narrow_window_retry_verifies_impact_r2_binding` | `operator.override` 已落账后的跨进程窄窗口重试中篡改 `r2` 或替换扫描文件 → `E_BOOTSTRAP_HOST_SCAN` / `E_BOOTSTRAP_SNAPSHOT_REUSE` 拒绝 |
| 同上 | `test_approved_bootstrap_bytes_unchanged` | 强断言 `.tmp/remediation_v3_bootstrap.py` SHA-256 恒为 `e574551f...` |

### 7.4 验证顺序与硬停点（严格串行，严禁并发跑自测与干跑）

1. **离线单测门**：串行运行 `.tmp/test_drw0065_registration_review.py` 与 `.tmp/test_drw0065_bootstrap_snapshot.py` 全绿，核验批准 bootstrap SHA-256 未变。
2. **封存证据与提示词**：运行 `.tmp/build_drw0065_upstream_evidence.py` → 运行 `.tmp/build_drw0065_dry_run_prompt.py`；核对仓内无后台进程。
3. **官方只读干跑**：串行运行 `.tmp/run_drw0065_dry_run.py`。**停点 S-1**：若 `gaps != []`，停下报告缺口，不得进入评审或注册；仅当 `gaps == []` 且 `dry-run-candidate-binding.json` 生成后继续。
4. **首钉独立评审**：运行 `.tmp/build_drw0065_review_prompt.py` → 运行 `.tmp/run_drw0065_review.py`。**停点 S-2**：确认 `reviews/DRW-0065.rev1.review.json` 为 `conclusion="pass"`、`findings=[]`、`reviews/` 下无 `.attempt*.log` 残留、`codist.review check --type drawing` 退 0 且 `review-binding-receipt.json` 已落盘；若为 `fail` 则停下处置。
5. **注册与 `impact@2 r2`**：持督导租约运行 `.tmp/register_drw0065.py` → 运行 `.tmp/remediation_v3_impact_record.py --revision 2` → 只读复核 `codist.drawing registry rebuild --check` 与 `codist.arch rebuild --dry-run`。
6. **V3 合法化基线同步与同令牌扫描 + Bootstrap**：按已批准流程完成基线同步 → 在即将起督导的同一宿主令牌下运行 `.tmp/check_drw0065_host_scan.py --require-impact-r2 --out dispatch/DRW-0065/protected-scan-bootstrap.json` → 运行 `.tmp/run_drw0065_bootstrap_with_snapshot.py` → 启动官方督导执行 `DRW-0065/T01`；**硬停点 S-3**：`T01` `accepted` 并完成精确 GitHub 同步后，执行 `supervisor pause --drain` 确认 `drained/frozen/零在途` 并停督导再 `drawing close`，绝不自动恢复 `DRW-0064/T01`。

### 7.5 风险与回归防护矩阵（回答必答问题 7）

| 风险面 | 可能破坏点 | 本方案的精确防护 |
|---|---|---|
| `REQ-44/144/171` 与官方 `dry_run` 门 | 干跑期间向仓内（含 `run/`）写实读日志触发 `E_DRY_RUN_WROTE_REPO` | `scripts/review.py --out` 保持在 OS `%TEMP%`；仅在 `dry_run.run()` 返回后才向 `dispatch/DRW-0065/` 写 sidecar，且全程严禁并发跑自测 |
| `REQ-127/130/136/187/207-209` 与官方 `review` 门 | 1) 向 `@2` 报告塞私有键致 `validate_report` 失败；<br>2) `reviews/` 残留 `.attempt1.log`；<br>3) 失败覆盖旧报告 | 1) 顺序绑定独立放 `dispatch/DRW-0065/review-binding-receipt.json`；<br>2) 评审临时输出放 `%TEMP%`；<br>3) 预清理旧报告、补齐 `drawing-four` 四问与 `AC-238` 判级后再原子发布 |
| Windows `CreateFileW` 句柄密封 | `CANDIDATE` 以 `FILE_SHARE_READ` 密封时若注册写回原路径会报共享冲突 | 已核实 `supervisor_queue.register_drawing_candidate` + `drawing_rituals.verify_signed_source` 只写 `drawings/archive/DRW-0065.rev1.md`，不改写 `drawings/DRW-0065.md`；`REVIEW_BINDING` 同样只读密封 |
| 跨进程窄窗口重试 | `bootstrap-before.json` 若混入易变字段（如 `at`/`pid`）会导致 crash 后跨进程续跑失败 | `preconditions.impact_r2` 仅存确定性 `{path,sha256,bytes_len,revision,cone_sha256,drawings}`，不含进程号或时间戳；窄窗口下 `original_physical = current_physical[:-1]` 与 `r2` 账本头精确一致 |
| `impact@2 r2` 与冲击锥门 | 漏把 `DRW-0065` 放进 `cone.inputs` 或 `r2` 早于注册写出 | 扫描与包装器双端校验 `verify_record(require_head=True)` + `verify_content` + `DRW-0065 rev1` 在 `cone.inputs` 与 `affected.drawings` 内 |
| 关图排空与 `DRW-0064/T01` 冻结 | `T01 accepted` 后 `supervisor_wake.py:84-86,144-146` 可能先触发 `stage=close` 自停，或误调 `before_tick()` 改变状态 | 保持 `DRW-0065.md:55-58` 已修好的双分支停点：若自停则不重启调度，先进程外精确同步 GitHub 再 `pause --drain`，仅用 `_read_state()` + `_gate_from_state()` 只读核验 `drained/frozen` 与栈顶弹回 `DRW-0064 rev3` |

---

## 8. 明确不做与顺延项（含 `AGENTS.md` §5 待办对照表）

| 待办 / 缺口项（来源） | 本方案处置 | 理由与归属里程碑 |
|---|---|---|
| `DRW0065-DRYRUN-GAPS` + 第 9 次恢复答卷 G1/G2（`TODO.md:1226`） | **本方案完整覆盖** | 闭合 `sidecar -> review`（G1）与 `impact r2 -> scan`（G2），解耦图纸内嵌可变脚本哈希 |
| 66 份材料 SHA-256 手抄随机失败 + 首钉评审 3 处新发现雷区 | **本方案完整覆盖** | `.tmp/read_drw0065_material.py` 实读回执 + `%TEMP%` 隔离 + 宿主确定性装配哈希 + `drawing-four` 校验 |
| `DRW0065-BOOTSTRAP-GUARD` / `B50` & `DRW0065-HOST-SCAN` / `B51`（`TODO.md:1227-1228`） | **保留既有成果并补齐 G2 时序边** | 保持批准 `.tmp/remediation_v3_bootstrap.py` 字节不变，不删历史缓存求绿 |
| `WORKER-ROUND-LIMIT-CONFIG` / `B49`（`TODO.md:1225`） | **明确不做（顺延 M10C 下一张图）** | 操作员仅授权实验值 `120 -> 3600`；`worker_runtime.py` 处于 `400/400` 顶格且归属后续图正式配置化 |
| `codist.next preflight` 声明写集硬拦截工具债（`TODO.md:11`） | **明确不做（顺延 M10C 后续建设图）** | `DRW-0065` 已完整声明 3 个预期写集文件，不受该工具债阻塞 |
| 把首钉全量评审门或锁内 repair 准入并入 `src/codist/*`（`REQ-213`/`REQ-214`） | **明确不做（顺延 M10C 后续正常队列图）** | 避免扩大 `DRW-0065` fix-only 生产范围、避免触碰 `DRW-0064/T01` 53 条冻结面与 0 行余量棘轮模块 |
| 修改 `.tmp/remediation_v3_bootstrap.py`、恢复 `DRW-0064/T01`、改 `portability` | **明确禁止** | 严格遵守操作员 `05:05` / `06:30` 授权边界与 `REMEDIATION-EXECUTION-V3.md` §2 |

---

## 9. 需要操作员 / 督导决定的问题

1. **报告落盘**：agy 只读调查未修改仓库；督导已读取完整规划报告、清理机器路径链接后整理落盘到本文件。
2. **路线决定：采用 A，不采用 C1**：
   - **选项 A（推荐）**：保持 V3 `#07` 的全量 214 REQ / 240 AC 首钉复核口径不变，按本文 §4–§7 实施路线 A（移除 `DRW-0065.md` 中两个可变 `.tmp` 脚本 SHA-256 字面量、补 G1 `review-binding-receipt.json` 与 G2 `@3` 扫描 `impact_r2` 绑定、用 `.tmp/read_drw0065_material.py` 宿主实读回执消除模型手抄 66×64 哈希并修复首钉评审 3 处雷区）。**无需新增操作员业务授权**（批准 bootstrap 字节与 `T01` 范围均不变），督导派一次设计链修复即可重跑干跑→首钉评审→注册。
   - **选项 C1（可选简化，仅当操作员希望裁撤双层全量评审时）**：鉴于官方 `prd_revision.review_gate`（`AC-213 c6`）已对 `reviews/PRD-0001.rev54.review.json` 验过 214 REQ / 240 AC 全量覆盖，由操作员明确授权 `reviews/DRW-0065.rev1.review.json` 仅按官方 `drawing` 范围覆盖 `T01 / REQ-212 / AC-238`（仍保留路线 A 的 G1/G2 与去手抄哈希修复）。若无特别指示，默认按**选项 A**推进最稳妥。

---

## 附：实施停点

- 由督导派一次设计链修复 worker，严格串行完成离线测试、证据封存、官方干跑、首钉评审、注册、impact r2、同令牌扫描与 bootstrap。
- 任一门失败即停，不自动进入下一步；不恢复 DRW-0064/T01，不改批准 bootstrap 字节，不写 Git 直至合法化基线同步门。
