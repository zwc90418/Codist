# Codist 全量里程碑审查（M1–M10C）与外部实战压测综合修复及演进方案

* **目标仓库**：`https://github.com/zwc90418/Codist`
* **基线提交**：`2246982d`（`Merge M10C foundation baseline (#2)`，含 `PRD-0001 rev53`、`ARCH-0001 rev74`、`DRW-0001..0064`）与 `fcce8920`（`Merge M10 sync snapshot (#1)`）
* **方案分支**：`docs/master-remediation-plan`
* **配套审阅台账**：[`docs/MILESTONE-AUDITS-M1-M10C.md`](./MILESTONE-AUDITS-M1-M10C.md)（含全部 15 个里程碑五维结论与 106 项问题逐条详情）
* **更新日期**：2026-12-06
* **输入证据全景**：
  1. **内部纵深审计（15/15 全量分里程碑五维审查报告）**：100% 覆盖 `docs/plan.milestones.json` 定义的全部 15 个里程碑（`M1`、`M2`、`M3`、`M4`、`M5`、`M5B`、`M5C`、`M6`、`M7`、`M7B`、`M8`、`M9`、`M10A`、`M10B`、`M10C`），累计实跑 235+ 个单测套件与全套 CLI 门禁，捕获 **106 项分级问题（33 项次 P0、39 项次 P1、25 项次 P2、9 项次 P3，去重收敛为 19 个独立内部根因簇）**。
  2. **外部横向压测（`TaskPulse` 真实项目端到端测试）**：按「2 个里程碑 `M1/M2` × 每里程碑 1 张图纸 `DRW-0001/0002` × 每图 2 个任务 `T01/T02` + 跨图模块写权移交」全流程实跑，捕获 **11 项外部项目 P0 级死锁/硬编码阻塞与 9 项 P1/P2 流程体验缺陷**。
  3. **核心产品目标对齐（面向编程薄弱用户的防屎山架构牵引）**：围绕「让 AI Agent 时刻被全局意识与架构思维牵引，杜绝陷入局部编码盲区堆出屎山」提炼 **8 项必做产品化与架构演进需求（OPT-01 ~ OPT-08）**。

## 一、全局诊断结论：当前系统的四大核心症结

综合全部 15 个里程碑代码审查与外部真实项目压测，Codist 的核心制度设计（单向契约链、只追加哈希链账本、写权独占与移交、独立通道编审分离）具备极高工程壁垒，但当前主干（`2246982d`）正处于 **“内部主干裂脑红灯 + 棘轮诱发语法变形 + 外部项目自举锁死 + 事中派工丢失全局架构视野”** 的交叉瓶颈期：

1. **主干合流缺乏原子门禁导致“裂脑瘫痪”（Split-Brain Mainline）**：PR `#2`（`2246982d`）仅从第二台机器同步了 `PRD rev53`、`ARCH rev74` 与 `DRW-0061..0064` 文档账本基线，漏合入 `supervisor_resume.py`、`supervisor_recovery_projection.py`、`supervisor_dispatch_wiring.py` 等源码与测试文件，导致 `codist.supervisor` 全线 `ImportError` 崩溃（连带击穿 M9/M10A/M10B/M10C 共 23 个测试套件），且 `arch check`、`impact check`（`hold=True`）、`review_debt check`、`portability check --all`、`prd_revision scan`、`grant list`、`doctor --preflight worker`、历史已收口图纸 `DRW-0022`（`E_LAYER_VIOLATION`）与在研图 `DRW-0061..0064` 的 `drawing check`、以及全部 15 个里程碑 `M1..M10C` 的 `closure check` 在干净主干上集体非零失败。
2. **机械物理行数棘轮触发严重 Goodhart 反噬（反纪律变形）**：`arch_ratchet` 仅卡单文件物理行数而不卡 AST 语义与动态执行，迫使 Worker 采取极端手段绕过门禁：最严重的是 `review_channel.py:812-822` 将 50+ 行安全校验逻辑压成 3,200 字符单行字符串通过 `exec(..., globals())` 动态执行并运行期 monkey-patch `ChannelAdapter`；其次 `supervisor_*.py`、`review_checks.py`、`slice_digest.py` 等 21+ 个模块累计出现 **1,466+ 处分号 `;` 单行多语句挤压**（如 `supervisor.py` 单行塞 33 个 `import`、全文件 265 处分号精准卡死 `400/400` 行）；`VerifiedLedgerReader` 被跨组件借壳塞进 `spec-arch` 的 `ratchet_inputs.py`；而 `submit.py`（`720/712` 行）已直接硬超棘轮上限，另有 `drawing_checks.py`（`2358/2358`）等十余个千行巨石模块处于 `0` 余量贴顶状态。
3. **重度自举耦合锁死了外部真实项目接入（Self-Hosting Lock-In）**：`arch_*`、`closure.py`、`claims.py`、`teaching.py` 等十余处硬编码了 `src/codist`、`M7` 基线、`rev19/rev4` 或封闭错误码表，且新建空项目（模块全为 `planned`）被 `arch_model.py` 直接拒绝；加之 M10B 文档审查冷启动缺作者通道 CLI、`prd confirm` 改文件字节令评审报告变 `stale`、`ARCH` 评审 `focus` 数组重排自拒、`prd_revision.py:1165` 首图漏传 `now`，导致外部项目在未打补丁前寸步难行。
4. **“事前重门禁”与“事中盲视野”断裂，尚未真正拉住编码 Agent 的全局架构意识**：`supervisor_bundle.py` 在向编码 Worker 派工时，仅打包孤立的单个 `Task` 与单条 `AC`，**剥离了 `ARCH` 全局分层拓扑、禁止依赖边、相邻模块真实 AST 接口签名与 `handover` 演进边界**；同时对编程基础薄弱的用户裸露了大量哈希计算、回执绑定与隐藏模块命令，亟需通过“全局架构罗盘注入 + 机械仪式自动化 + M10C 向导模式”完成最后一公里蜕变。

## 二、全量问题根因归并矩阵（内部 15 里程碑 106 项发现 + 外部压测联合索引）

为避免按里程碑零散打补丁造成二次返工，以下将全部 15 份审查报告（106 项问题）与外部压测问题按 **根因域** 去重归并为 **28 项工程修复条目（FIX-01 ~ FIX-28）**：

### A. 主干裂脑、真仓门禁红灯与仓库卫生类（Wave 0 止血项）

| 修复编号 | 级别 | 来源索引 | 核心问题与精确源码/文件路径 | 根治方案摘要 |
| :--- | :--- | :--- | :--- | :--- |
| **FIX-01** | **P0** | M2-F02, M5-F02, M9-F01, M10A-P0-2, M10B-P0-1/2, M10C-P0-1/3, BUG-01 | `supervisor_bundle.py:6` 强导入缺失的 `supervisor_resume.py`；`ARCH-0001 rev74` 标为 `existing` 的 `supervisor_resume`、`supervisor_recovery_projection` 及 `DRW-0059/0061..0064` 引用的 `supervisor_dispatch_wiring.py` 和 3 个恢复测试文件缺失 | 立即补合双机同步遗漏的恢复链源码与测试文件（或在源码落盘前回退 `ARCH` 状态为 `planned` 并解耦顶层强导入），恢复 `supervisor` 导入、`arch check` 与 `DRW-0061..0064` 图纸检查 |
| **FIX-02** | **P0** | M4-F01 | `arch/impacts/PRD-0001.rev53__ARCH-0001.rev74.json` 低于 `prd-candidates` 下限（漏 `ledger/review/supervisor` 组件与 `DRW-0064`），真仓处于 `hold=True` | 运行 `codist.impact prd-candidates --root .` 补齐机器推导下限，使 `codist.impact check --root .` 退 0 解除 `hold` |
| **FIX-03** | **P0** | M1-F02, M2-F03, M3-F02, M4-F02, M5-F02, M5B-P1-3, M5C-P1-1/P2-2, M6-F06, M7-F03, M7B-P1-3, M8-F05, M9-F06, M10A-P0-1, M10B-P1-3, M10C-P1-2 | `reviews/REVIEW-DEBT.json` 漏登 `DRW-0056, 0058..0064`；`review_debt.py:1050` 遍历 `(drawing_id, rev)` 未按图号去重致单图刷屏 7–11+ 次；`closure.py:1309` 复核已收口历史里程碑时无条件跑全仓新图债务门，阻断 `M1..M10A`（含 `M5B/M5C/M7B`）独立复核及 RUN6 收据重验 | `review_debt.py:1050` 改为按唯一 `drawing_id` 去重；补齐 8 张已注册图的评审记录/债务；为存在合法 `docs/closure/<M>.json` 与 `milestone.closed` 事件的历史里程碑提供基于收口快照的独立只读复核路径 |
| **FIX-04** | **P0** | M7-F04, M10B-P1-1, M10C-P1-1 | `src/codist/submit.py` 实测 `720` 行硬超 `arch/ratchet.json` `712` 行上限（`+8` 行） | 将收据核验与提交拼装拆出独立子模块，使 `submit.py` 回落至 `< 650` 行并收紧棘轮 |
| **FIX-05** | **P0** | M1-F01, M9-F05 | 入库文件 `run/investigations/ch-full-suite.out`（UTF-16LE）致 `portability check --all` 抛 `UnicodeDecodeError` 退 3 崩溃，且掩盖 `113` 处未豁免密钥/路径/主机名泄漏 | 移出 `run/` 临时文件并加 `.gitignore`；`portability.py:263` 捕获坏编码记为 `E_PORT_ENCODING` 继续扫描；全面脱敏 `reviews/*.json`、`supervisor*.py` 等 113 处命中 |
| **FIX-06** | **P0** | M1-F02, M4-F03, M5B-P1-1/3, M5C-P1-1/2, M6-F04, M7B-P0-1/P1-3, M8-F01/F06, M10A-P0-1/3 | 仓库状态与历史快照失调：入库草稿 `DRW-0055.candidate*.md` 击穿 `prd_revision scan`；孤儿 `DRW-0050.rev1.json` 缺 `.md` 正本；已收口 `DRW-0022 rev2` 按现行 `ARCH rev74` 校验触发 `E_LAYER_VIOLATION`（`domain` 依赖 `service`）；`test_arch_rubric` 6 份历史报告 SHA-256 漂移；`grant list` 含 4 组冲突授权；`PRD rev44` 确认人为 `agent`；已收口 `M10A` 事后挂靠未开工 `DRW-0060`；`PROGRESS.md` 过期且将已收口的 `DRW-0017/0018/0022` 标为“全部未开工” | 删除候选草稿并收紧 `prd_revision.py:141` 正则 `^DRW-\d{4}\.md$`；恢复/清理 `DRW-0050`；核查修正 `DRW-0022` 分层并对已收口历史图纸按注册锚定 `ARCH` 版本只读校验；恢复 6 份历史报告字节并配 `.gitattributes` 锁 LF；`grant revoke` 清冲突；补录 `PRD rev44` 操作员追认；闭环 `DRW-0060` 归属；修复 `PROGRESS.md` 历史收口图/REQ 终态继承并重跑 `plan --write` |

### B. 生产逻辑 Bug、跨平台兼容与单测回归类（Wave 1 清零项）

| 修复编号 | 级别 | 来源索引 | 核心问题与精确源码/文件路径 | 根治方案摘要 |
| :--- | :--- | :--- | :--- | :--- |
| **FIX-07** | **P0** | M2-F01, M4-F04 | `closure.py:1333,1391` 使用字符串字典序 `milestone >= "M7"` 在 `M10+` 恒为 `False` 静默跳过时效门禁；`closure.py:1331` 漏 `.astimezone()` 致跨时区 `today` 漂移 | 统一解析里程碑数值 `_milestone_num(m) >= 7`；调用 `arch_impact.verdict_day()` 统一本地日历日并同步 `test_arch_unblock` |
| **FIX-08** | **P0** | M6-F02, M7-F01, M10A-P1-1 | `closure.py:1132` 将 `cases` 执行产生的临时 `run.log` 误判为 `E_HEAD_MISMATCH`（6 例全败）；教学债 `open->waived` 改变收口 `content_digest`；`drawing.py:420` 提前返回短路了篡改豁免的 `LedgerError(E_LEDGER_SCHEMA)` | 收口防篡改快照仅锁定受控契约/源码/账本集并为 `cases` 提供独立工作暂存区；固定 `Activation.test_c5` 时钟与 `content_digest` 不变量；`waiver_seq` 非空时优先强验豁免哈希 |
| **FIX-09** | **P0** | M1-F03, M1-F04 | `ratchet_inputs.py:54` 在单删 `ledger/current.jsonl` 时静默返回 `[]`（`E_SEGMENT_TAMPERED` 退化为 `E_LEDGER_EMPTY`），`plan.py:136` 只读加锁凭空建 `.lock`；账本校验越界强读 `arch/ARCH-0001.rev57.md` | 恢复 `self.dir.exists()` 缺 `current.jsonl` 默认报 `E_SEGMENT_TAMPERED (exit 2)`，仅显式 `allow_empty_skeleton` 放行；只读命令不建锁目录；剥离账本段自证对外部 `arch/` 文件的耦合 |
| **FIX-10** | **P0** | M10B-P0-3, M10A-P1-3, M10C-P0-3 | `test_doc_review_run` 在 POSIX 下 7F+9E（通道探针误报 `no_channel`、探针全败分支丢弃 CLI `--at`、`receipt["exits"]` 漏记）；`test_review_bridge` 冷重建 `128` 垃圾文件上限（F-02）与 `256` 运行态表收缩（F-12）失败 | 修复 `channel_adapter` / `doc_review` POSIX 可执行探针与 `_default._runner` 路由；全败分支透传 `--at`；在 `os.scandir` 过滤前计入 `128` 上限并在 `close` 后触发运行态表淘汰收缩 |
| **FIX-11** | **P0** | M1-F06, M5-F01, M8-F02, M10A-P2-2, M10B-P1-2, M7-F06 | Python 3.12+ 裸 `venv` 无 `setuptools` 致 `test_cli_install` / `test_negative_cli` 必败；`channel_adapter.py:21,25` 写死 `parents[2]`；`test_m10_debt:711` 裸调 Windows `cmd /c mklink`；`test_m10_gate_hardening` 无 `pytest` 守卫；`doctor.py:218` 写死 PowerShell | 内置 40 行纯标准库 PEP 517/660 构建后端 `_build_backend` 实现零依赖离线安装；移除 `parents[2]` 改为配置/根路径注入；补齐 POSIX `os.symlink`、可执行位 `0o755`、`pytest` `skipUnless` 与绝对 `PYTHONPATH` |
| **FIX-12** | **P0** | M3-F01, M7B-P0-2, M6-F03, M10A-P1-2 | 仓库新增 `38` 项公开 CLI/错误码未进能力基线（`29` 项无 REQ/AC 认领，`AC-82` / `test_code_capability_trace` 5 项全败，冻结摘要 `92a35bba... != 009ee5b0...`）；`47` 个 CLI 能力无法被 `doctor._capture_parser` 截获；`doctor.preflight` 新增第 9 项破坏 `AC-218` | 为 29 项能力补齐图纸/PRD 认领并刷新能力基线；全仓 CLI 统一提供 `build_parser()` 消除技能漂移盲区；对齐 `AC-218` 预检项契约 |
| **FIX-13** | **P1** | M1-F08/09/11, M2-F05/07/08, M3-F04/05/06, M5-F05, M5B-P1-2, M5C-P1-2, M7B-P1-1/2, M8-F03, M10A-P2-2 | R6 退出码与错误流分裂；`dsh_bridge --title` 与 `evaluate --json` 死参数；`host_selfcheck` 空凭据判 `ok`；`note.py` 缺跨进程锁；`bootstrap.py` 漏检保留名与同名目录；`test_alignment_flow` 3 处失败（`E_ALIGNMENT_REQUIRED` 叠加与 L1 gap 误判）；`test_slice_digest_backfill` 硬编码 `58 != 64` 张图纸（耗时 `114.4s`）；`test_gate_liveness` 码表漂移；`test_six_ac_tightening_e2e` / `test_artifact_closure` / `test_m5b_checks` / `test_owner_handover` / `test_m10_hygiene` / `test_review_lenses` / `test_worker_entry` 回归 | 全仓统一 CLI 错误码信封（用法/输入错退 `3` 写 `stderr`）；透传 `--title`、清理 `--json`；`host_selfcheck` 验非空键；`note.py` 加文件锁；`bootstrap` 禁保留名；修复 `alignment.py` 错误码叠加与 L1 gap 回归；将 `test_slice_digest_backfill`、`test_owner_handover`、`test_m10_hygiene` 改为不变量/快照断言消除硬编码与长耗时；同步其余回归测试 |

### C. 架构纪律违规、越层依赖与巨石债重构类（Wave 2 治本项）

| 修复编号 | 级别 | 来源索引 | 核心问题与精确源码/文件路径 | 根治方案摘要 |
| :--- | :--- | :--- | :--- | :--- |
| **FIX-14** | **P0** | M6-F01 | **高危纪律对抗**：`review_channel.py:812-822` 用单行字符串 `exec(..., globals())` 动态注入安全函数并运行期 monkey-patch `ChannelAdapter` | 立即删除 `exec()` 与 `_install_inproc_hooks()`，拆为正规模块 `channel_argv_guard.py` 显式注入；在 `arch_layers.py` 静态封禁 `exec` / `eval` |
| **FIX-15** | **P0** | M1-F04/F05, M7-F02, M8-F04, M9-F02/F05 | `VerifiedLedgerReader` 错放 `spec-arch`；`worker_receipt.py` 调私有 `_read_head` 并 `store.path.open("rb")`；`worker.py` 与 `supervisor_*.py` 等 10+ 处直引 `current.jsonl`；普通派工 `doctor.preflight` 越界读 L4 `arch/ratchet.json` | 新建 `ledger_reader.py` 归位 `ledger` 组件；在 `Ledger` 暴露标准状态/前缀指纹接口清退全部 `current.jsonl` 直引；隔离普通派工预检与 L4 清债文件读权 |
| **FIX-16** | **P0** | M1-F07, M2-F04/F06, M7-F02, M7B-P0-1, M9-F03 | 8 个 `domain` 模块直接做磁盘 I/O（`decision`, `prd_consistency`, `arch_layers`, `arch_model`, `worker_receipt`, `supervisor_budget`, `supervisor_queue`, `supervisor_reconcile`）；`ledger_codes.py` 混入业务导入；`arch_cas`/`arch_truth` 零调用空转；`arch_layers.py` 漏扫标准库 I/O | 将全部文件读写上移至 `io/service` 注入纯内存数据；恢复 `ledger_codes.py` 零业务依赖；接线或正式退役 `arch_cas`/`arch_truth`；升级 `arch_layers.py` 拦截 `domain` 标准库 I/O 与 `service` 层 `argparse` |
| **FIX-17** | **P1** | M9-F04, M7B-P2-1, M10A/B/C-P2-1, M1-F08, M2-F09, M3-F03/F07, M4-F05/F06, M5-F03, M5B/M5C-P2-1, M6-F05 | 21+ 个模块存在 **1,466+ 处分号 `;` 单行压缩**；8 个 `service` 模块内嵌 `argparse`；3 个 `cli` 模块（`review.py` `2089L`, `doctor.py` `1380L`, `next.py` `637L`）承载重业务且 `scaffold->next` 跨 `cli` 导入；`drawing_checks.py`（`2358/2358`）等 12+ 个巨石文件 `0` 余量贴顶 | AST 门禁禁止生产代码使用 `;` 拼接多语句；统一剥离 `service` 层薄 `cli` 壳、下沉 `cli` 层重编排至 `service`；按规则子域渐进拆解 1,000+ 行巨石模块并下调棘轮水位 |
| **FIX-18** | **P2** | M1-F10, M2-F10, M3-F08, M4-F07, M5-F06, M6-F07, M7-F04/F05, M8-F06, M9-F05/F07, M10B/C-P2-2 | `activation.py:81` 与 `supervisor_preview.py` 调时钟未显式注入/白名单；`ARCH-0001 /drivers/7` 未校准；`DRW-0005/0007/0021/0023/0024` 残留历史告警债；M1–M9 共约 **55 条 `E_PRD_CONTRACT_DEBT`** 将于 `2026-12-31` 到期（含污染真仓的 `rotate --force` 写盘 AC） | 收敛时钟参数由 CLI 统一注入；完成 `/drivers/7` 校准与图纸陈旧豁免清理；在 `2026-12-31` 前将写盘 AC 改指沙盒单测、将已有单测的 `manual` AC 转正为 `cases/command`、双判据 AC 拆分为独立 `cases` |

### D. 外部真实项目解耦与全链路体验打通类（Wave 3 外部赋能项）

| 修复编号 | 级别 | 来源索引 | 核心问题与精确源码/文件路径 | 根治方案摘要 |
| :--- | :--- | :--- | :--- | :--- |
| **FIX-19** | **P0** | BUG-02, BUG-11, OPT-01 | `arch_clock.py`, `arch_model.py`, `arch_layers.py`, `arch_ratchet.py`, `closure.py:736`, `teaching.py`, `plan_render.py` 多处写死 `src/codist`、`CLOCK_SEAL`、`M7` 基线与 `HANDOFF.md`；拒绝全 `planned` 新建空项目；外部项目收口静默跳过 `ARCH` 检查 | 统一从 `.codist/config.json` 读取 `source_roots` 与项目配置；时钟密封改为 Codist 自检而非强求用户项目含 `clock.py`；支持 Greenfield 全 `planned` 模块首版 `ARCH` 注册并在收口时强制核验落盘转正 |
| **FIX-20** | **P0** | BUG-03, BUG-04 | `claims_check.py:113` 遇单元素列表 `target` 抛 `TypeError`；`claims init` 生成旧 `@1` 结构直接被 `claims check --strict` 拒绝，且 `--project` 路径解析与 `sources init` 相反、默认写死 `reqdiscuss/codist` | `claims_check.py` 归一化单元素列表；升级 `claims init` 直接生成 `@2` 兼容完整摘要结构；默认从 `.codist/config.json` 读取 `project_name` 并统一 `reqdiscuss/<project>` 路径约定 |
| **FIX-21** | **P0** | BUG-05, BUG-06, OPT-03 | 新项目跑 `review run` 缺作者通道事实无 CLI 可解，且 `review_inputs.py:232` 与 `doctor` 对 `custom-cli` 只读策略判定矛盾；`prd confirm` 改文件字节导致评审报告立即 `STALE`、重跑又禁覆盖（三角死锁） | 四类文档评审统一绑定**剥离 `confirmation` 后的规范化内容哈希**；提供 CLI/配置声明作者通道并在注册持锁事务内自动完成回执绑定；统一 `custom-cli` 只读判定口径 |
| **FIX-22** | **P0** | BUG-07, BUG-08, BUG-09 | `review.py` 排序 `ARCH` `macro.focus` 致 `arch register`（`review_checks.py:1566`）自拒报告；首版 `(PRD rev1, ARCH rev1)` 误触发 `Impact Hold` 且 `--bootstrap` 写死 `rev19/rev4`；`prd_revision.py:1165` 首图复核 PRD 漏传 `now` 致永久判红 | `review_checks.py:1566` 对 `focus` 归一化排序后比对；首版 `(rev1, rev1)` 基线免除变更影响锥 Hold 并删除 `rev19/rev4` 硬编码；`prd_revision.py:1165` 传入 `ledger_store.utc_now_ms()` |
| **FIX-23** | **P1** | BUG-10, M5-F04, M10C-P3-1, 外部压测 P1 | 统一入口 `codist` 漏挂 `18` 个模块且 `init`/`next` 缺 `--root`；`dispatch activate` 不激活 `entry` 任务且半自动模式缺 `task.activated`/`code_bundle` CLI；外部业务错误码被拒；`next_model` 输出虚构技能名；`codist-flow` 教过时语法；`dry_run` 误杀 `"open"` 子串；`touches` 触发词与 `determinism` 隐式耦合易踩坑 | `entry_authority.FORWARD` 挂齐全部操作员子命令并补齐 `--root`；提供单步激活与 `code_bundle` CLI；支持项目自定义错误码前缀；对齐 `next_model` 与 `skills/`；改进 `dry_run` 结构化缺口标记与 `touches` 校验提示；支持 `ledger verify` 一次全检 |

## 三、面向“小白防屎山 + 全局架构牵引”的五大核心演进工程（FIX-24 ~ FIX-28 / OPT-02 ~ OPT-08）

在清零上述历史债务与外部阻塞后，为真正兑现 **“让编程基础薄弱的用户借力 AI 稳定驾驭中大型项目，时刻用全局意识拉住 Agent”** 的核心愿景，实施以下五大高杠杆产品与内核升级：

1. **FIX-24（对应 OPT-02）——派工上下文置顶注入 `[GLOBAL ARCHITECTURE COMPASS]`（实时全局架构罗盘）**：
   * **改造位置**：`src/codist/supervisor_bundle.py` + 新增 `src/codist/arch_compass.py`（`service` 层）。
   * **核心机制**：每次为编码/修复 Worker 组装 Prompt 时，自动压缩注入 `800–1,500 tokens` 的全局导航块：① 项目分层与组件全景及当前模块坐标；② 用 AST 实时提取当前模块**允许调用的上下游相邻模块公开函数/类签名与首行说明**（消除跨任务盲猜参数与重复造轮子）；③ 显式禁令（严禁 `import` 的层、严禁新建重复工具函数、剩余行数/复杂度额度）；④ 跨里程碑 `handover` 演进预留提示（防局部写死导致下一里程碑推倒重来）。
2. **FIX-25（对应 OPT-04 & OPT-01 多语言）——AST 语义反屎山门禁与全栈双语分层探针**：
   * **改造位置**：`src/codist/arch_ratchet.py`、`src/codist/arch_layers.py`、`src/codist/code_bundle.py`。
   * **核心机制**：从“只管物理行数”升级为五项零依赖 AST 语义硬指标：① 禁 `;` 多语句同行挤压与禁 `exec/eval`；② 单函数圈复杂度 `<= 12`、最大控制流嵌套深度 `<= 4`；③ 函数参数个数 `<= 6`（引导显式数据结构替代裸字典传递）；④ 跨模块 AST 归一化子树克隆检测（`>15` 行同构逻辑直接报错并提示复用已有模块函数）；⑤ 禁吞异常（`except Exception: pass`）。同时内置百行标准库词法扫描器支持 **TypeScript / JavaScript (`import ... from`)** 分层校验，覆盖 `Python + React/Next.js` 主流全栈项目。
3. **FIX-26（对应 OPT-06 & OPT-07）——图纸级“接口契约桩先行”与“依赖锥自动回归门”**：
   * **改造位置**：`src/codist/scaffold.py`、`src/codist/submit.py`、`src/codist/closure.py`。
   * **核心机制**：升级 `scaffold` 支持从 `cases` 型 AC 与图纸 `deliverables` 自动生成模块空接口签名桩与测试类名占位桩，在 `T01..Tn` 动工前物理对齐所有符号契约；在 `submit` 与 `drawing close` 时根据 `ARCH` 反向依赖图自动计算出受影响的历史测试集（Impact Test Cone）并强制复跑，彻底终结“新里程碑把旧里程碑改红却浑然不知”的回归腐化。
4. **FIX-27（对应 M10C 落地 + OPT-03 & OPT-05）——面向小白的“向导式自动驾驶双轨模式”**：
   * **改造位置**：完成 `M10C` 全部 8 条需求（`DRW-0064` 的 `REQ-210/211` + `REQ-183/189/191/194/199/200`）并封装顶层 `codist approve` / `codist autopilot`。
   * **核心机制**：① `codist interview` 分 3 轮大白话追问需求边界，后台自动落盘锚点、`claims` 与首版 `PRD`；② 打通设计阶段 Worker 自动编排，用户确认需求后由督导自动推进 `ARCH → Milestones → Drawing` 设计与独立审查；③ `codist approve` 自动代办底层签名与回执入账；④ 全程仅在“确认需求清单、确认架构阶段、验收阶段成果”三个节点向 `codist inbox` 推送 3 行大白话决策卡；⑤ 小修小改走受控半径的 `codist fastlane`（`<=2` 文件、`<=40` 行、零破测试）。
5. **FIX-28（对应 OPT-08）——零依赖单文件 `docs/DASHBOARD.html` 架构与健康度驾驶舱**：
   * **改造位置**：`src/codist/plan_render.py` 新增静态 HTML 渲染出口。
   * **核心机制**：每次 `codist plan --write` 同步产出一份纯静态无外部依赖的 `docs/DASHBOARD.html`，直观呈现分层模块热力方块图（绿/黄/红健康度）、里程碑 REQ/AC 绿灯进度条与待拍板 `Inbox` 事项，让不看代码的小白用户一眼掌控全局。

## 四、分阶段无损实施路线图与验收标准（6-Wave Execution Plan）

严格遵循“先止血恢复主干全绿 → 再清偿底层契约与架构纪律 → 再解耦外部项目 → 最后叠加全局罗盘与小白自动驾驶”的工程依赖顺序，分 **6 个波次（Waves）** 实施：

| 波次 | 阶段目标 | 包含修复项 | 预计工期 | 硬性收口准出判据（Exit Criteria） |
| :--- | :--- | :--- | :--- | :--- |
| **Wave 0** | **主干止血与裂脑恢复** | `FIX-01` ~ `FIX-06` + GitHub Actions 基础门禁 | 1–2 天 | `codist.supervisor --help`、`arch check`、`impact check`、`review_debt check`、`portability check --all`、`prd_revision scan`、`grant list`、`plan --check`、`DRW-0022/0061..0064` `drawing check` 及 `M1..M10A`（含 `M5B/M5C/M7B`）`closure check` 在 Linux/Windows 全退 `0` |
| **Wave 1** | **逻辑 Bug 与全量测试清零** | `FIX-07` ~ `FIX-13`（含内置 PEP 517 后端） | 2–3 天 | 干净裸 Python 3.12 `venv` 下离线 `pip install -e . --no-build-isolation` 成功；全仓 `307` 个测试套件 **0 Failure / 0 Error / 0 非预期 Skip** |
| **Wave 2** | **架构纪律拨乱反正与拆巨石** | `FIX-14` ~ `FIX-18` | 4–5 天 | 全仓 `0` 处 `exec/eval`、`0` 处生产 `;` 多语句压行、`0` 处 `domain` 标准库 I/O、`0` 处 `service` `argparse`、`0` 处越界直引 `current.jsonl`；`2026-12-31` 临期契约债清零；核心超限文件全部留出 `>=15%` 棘轮余量 |
| **Wave 3** | **外部项目解耦与全链畅通** | `FIX-19` ~ `FIX-23` | 3–4 天 | 在零补丁原版 `codist` 上从空目录跑通外部样本项目 `TaskPulse`（`M1` + `M2` 双里程碑、跨图写权移交、文档与代码双审查、双收口）全程 **0 人工改账本、0 硬编码报错** |
| **Wave 4** | **全局架构罗盘与语义防屎山** | `FIX-24` ~ `FIX-26` | 5–7 天 | `supervisor preview` 包含完整 `[GLOBAL ARCHITECTURE COMPASS]` 与上下游真实接口签名；AST 圈复杂度/克隆门禁、接口契约桩与依赖锥自动回归测试门全部上线并通过变异测试 |
| **Wave 5** | **M10C 收官与小白自动驾驶** | `FIX-27` ~ `FIX-28` | 5–7 天 | `M10B` 与 `M10C` 正式 `closure confirm` 收口；通过 `codist interview` + `autopilot` + `inbox` + `DASHBOARD.html` 完成 1 个 `Python + TypeScript` 全栈中大型样本项目验收 |
