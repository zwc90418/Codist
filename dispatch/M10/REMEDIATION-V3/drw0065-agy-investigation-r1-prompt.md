# DRW-0065 多轮未收敛机制调查（agy 只读）

你是 agy 调查 worker，独立只读调查员。本班职责：查清 DRW-0065 注册前干跑为什么多轮仍不能稳定收敛，给出有证据的机制根因与最小修复方案。不得修改任何仓库文件，不得运行会写盘的测试/扫描/干跑/评审/注册/派工，不得写 Git。

操作员明确要求：先全面的信息，包括前几轮的问题、必读文件，找出“为什么 7 轮都无法修复”，然后再决定修复方案。不要继续零散补洞，不要只复述最新两条缺口。

## 一、当前事实与停点

- 项目：Codist 施工链工具；当前活动图仍是 DRW-0064 rev3，DRW-0064/T01 冻结。
- DRW-0065 rev1 是未注册、未签字、未激活的首张独立 fix-only 修复图，只含 T01/REQ-212/AC-238。
- PRD rev54、ARCH rev76、plan rev43 已注册；impact@2 r1 已写；r2 尚未写。
- 当前候选 `drawings/DRW-0065.md`：53457 bytes，SHA-256 `debd916095d0a6f464fb9b9a4ba88bd9dc395084c844078fc883e9103101e7c9`，drawing_hash `f57719124848742f18f55a0b1269cb2c489567345d29007645da96fd8a26cbe7`。
- 当前干跑 prompt：66 份材料，SHA-256 `736fb32c58bfb90f60159c42fa9d46850b49a531f5a206f0ce9eaef80ce22a22`。
- 当前上游证据 SHA-256：`b5b5f30ae9661a97bbe8fcb65e2ebc76ebd7035d5ca9ed894d2891e866a019d5`。
- 快照包装器 SHA-256：`5004eab084b82a65cc89f660ea98de5381fb5608a6836c2bbdf4a73eacd820bc`。
- 注册入口 SHA-256：`07c7b4a9a89f0cc59c96f565bf334d366a9211c83729a591b46200eb660566ff`。
- 批准的 `.tmp/remediation_v3_bootstrap.py` SHA-256 必须保持 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 正式 `dispatch/DRW-0065/dry-run.md` 仍停留在第六轮 7 缺口记录；之后两轮均被 runner 校验拒绝，没有形成放行记录。
- 当前没有候选绑定 sidecar、没有首钉评审报告、没有注册/激活/派工。

## 二、完整轮次谱系

1. 首次：Windows Codex 只读沙箱拒绝临时 cwd，3 条访问缺口；未作放行依据。
2. 第二次：code worker 120 秒硬上限导致 timeout（B49）；操作员只授权把 code 实验值改为 3600 秒。
3. 第三次：8 项图纸缺口。
4. 第四次：9 项图纸缺口。
5. 第五轮：3 项包装器/扫描身份缺口。
6. 第六轮：1 项首钉报告 baseline/锁内同字节绑定缺口。
7. 第七轮：7 项新缺口（FILETIME 偏移、租约回退、材料清单精确绑定、精确字节执行、同令牌扫描/impact r2 前置绑定、宿主路径禁写、关图自行停机分支）。worker 已完成终态，官方 no-model 重放为 7  gaps。
8. 操作员授权 `gpt-6.2-sol` worker 修复上述 7 项后的下一轮：恢复答卷提出 4 项（跨进程 override 重试、扫描零错误/指纹、干跑全文绑定、上游证据过期）。worker 修复并补测试。
9. 最近一轮：恢复答卷提出 2 项真实缺口（见下），但答案材料哈希有 1 处转写错误，runner 再次拒绝。

### 反复出现的非仓库失败

- 第七轮模型答卷的 66 份 `materials_read` 中，`src/codist/supervisor_queue.py` 与 `docs/M2-DESIGN-REVIEW.md` 两项哈希转写错误。
- 最近一轮答卷的 66 份 `materials_read` 中，`dispatch/M10/design-m10c-foundation.md` 一项哈希转写错误。
- 两次都是路径齐全、数量正确，仅手抄 64 位哈希出错，导致官方 runner 在记录干跑结果前拒绝。
- 另一次宿主扫描自测与官方干跑并发，自测产物触发 `E_DRY_RUN_WROTE_REPO`；该问题已通过串行执行避免。

## 三、最近一轮恢复的 2 项真实缺口

### G1：首钉报告与本次正式干跑之间缺顺序证据

`.tmp/run_drw0065_review.py` 在评审前后核对当前 sidecar，但评审产物没有绑定 sidecar SHA-256。`.tmp/register_drw0065.py` 分别校验干跑绑定和报告，无法证明报告是在当前零缺口干跑之后生成。候选与材料字节相同时，旧报告仍可能满足注册检查。应让评审启动器生成同时绑定报告原始字节和当前 sidecar 的收据，并在注册时密封复核。

### G2：宿主扫描无法证明发生在 impact@2 r2 落盘之后

bootstrap 锁内核对宿主扫描与 impact r2 各自字节，但扫描 @3 记录没有绑定 r2 原始字节。r2 落盘不推进账本头，其路径也不在官方 `worker._protected` 集合中。因此注册后、r2 落盘前采集的扫描仍可能通过锁内比较。应由宿主扫描入口读取并绑定当次 r2 字节，再由快照包装器在首跑和窄窗口重试中复核。

恢复答案：`.tmp/recovered_drw0065_dry_run_answer_r8.json`，SHA-256 `6532f314c92514d8818d19635e168a7153102ceef3a92ca1d87ae1a15f7981b0`。

## 四、必读材料

### 规则与全套设计

完整阅读 `AGENTS.md`、`docs/roles/SUPERVISOR.md`、`docs/roles/WORKER.md`、`docs/roles/REVIEWER.md`、`docs/REMEDIATION-PLAN-V2.md`、`docs/REMEDIATION-EXECUTION-V3.md`、本轮 reqdiscuss 与 coverage、当前注册 PRD rev54、ARCH rev76、plan rev43、DRW-0064、DRW-0065、`docs/TODO.md` 及 V3 状态/交接/止损记录。

### 干跑与评审材料

完整阅读 `dispatch/DRW-0065/dry-run-prompt.md` 列出的全部 66 份材料，不得只读摘要。重点包括：

- `dispatch/DRW-0065/dry-run-gap-closure.md`
- `dispatch/DRW-0065/upstream-evidence.json`
- `.tmp/recovered_drw0065_dry_run_answer_r7.json`
- `.tmp/recovered_drw0065_dry_run_answer_r8.json`
- `dispatch/M10/REMEDIATION-V3/drw0065-design-repair-r7.md`
- `dispatch/M10/REMEDIATION-V3/status.md`
- `docs/TODO.md` 的 DRW0065 条目

### 实现与官方契约

完整阅读：

- `.tmp/register_drw0065.py`
- `.tmp/run_drw0065_dry_run.py`
- `.tmp/build_drw0065_dry_run_prompt.py`
- `.tmp/build_drw0065_review_prompt.py`
- `.tmp/run_drw0065_review.py`
- `.tmp/run_drw0065_bootstrap_with_snapshot.py`
- `.tmp/check_drw0065_host_scan.py`
- `.tmp/drw0065_host_identity.py`
- `.tmp/drw0065_protected_snapshot.py`
- `.tmp/build_drw0065_upstream_evidence.py`
- `.tmp/test_drw0065_registration_review.py`
- `.tmp/test_drw0065_bootstrap_snapshot.py`
- `.tmp/remediation_v3_bootstrap.py`（只读，批准字节不可改）
- `.tmp/remediation_v3_impact_record.py`
- `src/codist/dry_run.py`
- `src/codist/worker.py`
- `src/codist/review_schema.py`
- `src/codist/review_checks.py`
- `src/codist/review_record_gate.py`
- `src/codist/supervisor_queue.py`
- `src/codist/supervisor_lease.py`
- `src/codist/supervisor_wake.py`
- `src/codist/impact_cone.py`
- `src/codist/impact_points.py`
- `src/codist/arch_impact.py`
- `scripts/review.py`

## 五、必须回答的问题

1. **收敛机制根因**：为什么每轮修复后 reviewer 都能提出新的“顺序证据/字节绑定/进程证据”缺口？是真实设计缺陷、测试盲区、过度工程、提示词诱导，还是验证责任放错层？
2. **材料哈希转写失败**：要求模型逐字回显 66 份 SHA-256 是否是当前流程的结构性缺陷？官方 `dry_run.py` 已经怎么校验 `materials_read`？宿主应如何在不过度修改生产代码的前提下证明“完整阅读”，避免模型手抄哈希成为随机失败源？
3. **顺序证据**：G1 的最小正确修法是什么？应改评审收据、注册收据、官方 review gate，还是把首钉评审纳入官方 `codist.review run`？给出文件级方案与测试。
4. **扫描与 r2 时序**：G2 的最小正确修法是什么？扫描记录绑定 r2 哈希是否足够？还需要哪些不变量？
5. **是否应停止继续叠加 sidecar/wrapper**：当前方案已有候选绑定 sidecar、@3 快照、@3 扫描、注册收据、评审收据等多层证据。是否存在更简单、更权威、不会每轮再生新缺口的方案？如有，给出 A/B/C 与推荐。
6. **修复计划**：在“不修改批准 bootstrap 字节、不扩大 T01 生产 scope、不手改账本/注册表/已注册图纸”的约束下，列出最小文件集、具体改动、离线测试、官方干跑/评审/注册验证顺序与停点。
7. **风险与回归**：哪些现有 REQ/AC、官方 gate、Windows 封装、跨进程重试、impact r2、关图排空可能被新方案破坏？

## 六、输出格式

将最终报告写入 `dispatch/M10/REMEDIATION-V3/drw0065-agy-investigation-r1.md`，中文，结论先行，包含：

1. 一句话结论与把握程度；
2. 七轮未收敛的机制根因链；
3. 已证实事实 / 高概率推断 / 待验证假设，逐条附文件行号或证据路径；
4. 对 G1/G2 的最小修复方案；
5. 对材料哈希转写随机失败的结构性方案；
6. A/B/C 路线比较与推荐；
7. 文件级修复计划、测试矩阵、验证顺序；
8. 明确不做与顺延项；
9. 任何需要操作员决定的问题。

不得声称已修复、已通过干跑或已注册。不要为凑答案提出没有证据的断言。
