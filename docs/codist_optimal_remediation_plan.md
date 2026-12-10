# Codist 四方会审最优修复与演进实施方案（v2 终审可执行版）

* **目标仓库**：`https://github.com/zwc90418/Codist`
* **公共基线**：`main @ 2246982d25847e6772893d561e75bcba52f85963`（`Merge M10C foundation baseline (#2)`）
* **会审收敛输入**：
  1. 分支全量审计与外部压测基线（`origin/docs/master-remediation-plan @ ff46dd23`）；
  2. Reviewer《证据校准版》与督导《修复优先级与实施方案》首轮融合稿；
  3. **本轮 Worker 10 条反驳补条件 + 督导 4 条修正要求 + 2 处开工前实测纠错**（已逐条对照 `2246982d` 源码行号核实验证并全量吸纳）。
* **方案状态**：供操作员签批的终审施工定稿。采用 **“5 阶段 × 16 个单责原子包”**（将原大包拆解为可独立评审、独立回滚、代码修复与治理裁决解耦的最小单元）；未获签批前不改写受保护契约块，绝不触碰主工作区任何文件或 Git 索引状态。
* **修订日期**：2026-12-06

## 一、本轮 16 条会审意见逐项核实与采纳裁定总表

经逐行核对仓库源码（`supervisor.py:61`、`portability.py:333`、`review_channel.py:835`、`test_isolation.py:115-142`、`drawing_schema.py:938`、`supervisor_wake.py:168,186`、`supervisor_queue.py:353`、`impact.py:440,470`、`PRD-0001.md:5709,6385`），Worker 与督导指出的 **16 项问题全部成立**，裁定与修正落点如下：

| 编号 | 提出方与核心质疑 | 源码核实结果 | v2 定稿修正落点 |
| :--- | :--- | :--- | :--- |
| **W-01** | `OP-00` 重定向 `.tmp/` 写了主工作区，`git status` 会刷 `.git/index` stat | 属实：任何主工作区内重定向与常规 `git status` 均破坏只读承诺 | 改用仓外只读脚本枚举主工作区文件与 `git --no-optional-locks diff` 哈希，输出全写 `../Codist-clean/.evidence/`，验收比对**内容与 diff SHA-256 不变**（`OP-00`） |
| **W-02 + S-Pre1** | WIP 已修清单漏列 `M10 now`、`wait --timeout-s`、`submit 720`、`F-02/F-12` | 属实：且 `supervisor.py:62` 在公共基线 `2246982d` 已设 `--timeout-s` 为 `required=True` | 全部列入 `OP-00` 最小重放对照清单；`OP-04c` 不重造 `wait` 参数，改为修复旧调用点与过期夹具（如 `test_supervisor_budget.py:285-292`） |
| **S-01** | `OP-01` 要求提取两个恢复模块却排除 `ledger_time_view`，但 WIP 中二者第 13/11 行直接导入它 | 属实：只拷前两个文件仍会立即 `ImportError` | `OP-00/01` 先查双机/历史提交有无不依赖 `ledger_time_view` 的匹配版；若仅存当前 WIP 版，则显式将 `ledger_time_view` 纳入最小依赖闭包（核验保持现行账本读语义并走 `provisional` 登记） |
| **W-03** | `OP-02` 写 `adapters / domain` 含糊，Codist 要求单一 `component` 与单一 `layer` | 属实：`ARCH-0001` 中 `adapters` 是 `component`，`adapter/domain/cli/io` 是 `layer` | 显式写死唯一键值：`channel_argv_guard` 为 `component="adapters", layer="domain"`；`review_host` 为 `component="adapters", layer="cli"`（`OP-02`） |
| **S-Pre2** | `portability --all --paths-from` 互斥退 `3`；`python -I -m codist.review_host` 找不到 `codist` | 属实：`portability.py:333` 严格二选一；`-I` 剥离 `PYTHONPATH` 与 `cwd` 致源码环境 `-m` 失明 | `portability` 在 Git 树只用 `--all`，无 `.git` 导出树只用 `--paths-from`；`review_host` 改按脚本路径 `python -I -X utf8 <code_root>/codist/review_host.py` 启动并强验 `codist.__file__` 归属受测 `code_root`（`OP-02` / 第六节） |
| **W-04 + S-04** | `OP-03/04` 混杂代码修复与治理裁决；历史复核、当前健康、`impact` 三步与单文件额度需分清 | 属实：`impact.py:470` `prd-candidates` 仅只读，`record --write` 才落盘；`AC-210` 仅定义单文件限期额度 | 拆为 `OP-03a/b/c` 与 `OP-04a/b/c`；分离“历史快照复核”与“当前源码健康检查”；写清 `impact` 候选→登记→解阻三步；棘轮本轮只修单文件二次分配死口，不造跨模块增长池 |
| **W-05** | `OP-05` 全局禁 `sys.modules` / 方法覆写会误杀 `test_isolation.py:115-116,142` | 属实：`test_isolation.py` 故意覆写 `os.stat/open`、`Popen.__init__` 与 `sys.modules` | 取消全局 `setattr/sys.modules` 禁令；精准封禁业务/评审模块对 `ChannelAdapter`、`review_report`、`agents_config` 等已导入组件对象的运行期替换；`test_isolation.py` 整文件纳入带哈希锁定的审计白名单（`OP-05`） |
| **W-06** | `OP-05` 只比对文件分号总数可被“删一处旧分号、加一处新分号”绕过 | 属实：纯计数守恒无法阻止新增压行 | 新文件多语句物理行与 `except Exception: pass` 必须为 `0`；存量文件基线记录**归一化 AST 语句行结构指纹多重集**，任何不在基线指纹中的新增多语句行或新增吞异常立即阻断（`OP-05`） |
| **W-07 + S-02** | `OP-07` 七段双模块首版过重，且 Python `*args`/装饰器/重导出下静态判符号与 `arity` 易误拦 | 属实：`AC-186` 已允许当前任务切片带 `module_constraints`，盲目硬拦动态签名会误伤合法代码 | 拆为两步：`OP-07a` 先在 `worker_prompt.code_evidence()` 轻量注入项目位置、复用入口与受影响调用方，仅硬拦静态可确证禁边，符号/`arity`/重复 API 先作评审线索；`OP-07b` 视实战效果再升级独立七段 schema，且硬拦严限“导入+定义+无变参无装饰器均 100% 静态可证”场景，其余一律标 `unsupported/warn` |
| **W-08 + S-03** | `OP-08` 借 `fix-only` 绕 `repair` 停机是新 Goodhart；恢复目标不该写死 `DRW-0064`；自动选测应独立且先观察 | 属实：`supervisor_wake.py:168` 未区分有无 `task_guidance.md` 的 `repair`，`drawing_schema.py:938` 二者同属修复类 | 拆为 `OP-08a`（修复 `wake.py:168` 区分有指引/授权 `repair` 与无指引 `repair`，严禁借 `kind` 钻空子；补 `push_repair` 锁内零在途复核；动态按 `next` 与账本恢复原活动图并先验 `REQ-210` 边界）与 `OP-08b`（独立自动选测包，先输出候选与理由验证覆盖，可靠后再转阻断） |
| **W-09** | `OP-09` 单里程碑双任务 E2E 太弱，且单包塞入外部解耦+M10B+M10C 太庞大 | 属实：单里程碑无法验证跨里程碑移交与历史回归门 | 将 `OP-09` 拆为 `OP-09a`（外部解耦 + **2 里程碑 × 2 图纸 × 1 次跨图 `HANDOVER` × M2 改共享规则触发依赖锥回归** E2E）、`OP-09b`（`DRW-0064` 与 M10B 收口）、`OP-09c`（M10C 访谈/`inbox`/`fastlane@1`） |
| **W-10** | 首版 `(PRD rev1, ARCH rev1)` 免除 Hold 表述过强，易变永久豁免后门 | 属实：首版只是“无前序 base 可算 delta”，并非免除覆盖校验 | 改为：无前版 base 时按**首版全量范围校验 REQ/组件覆盖完整性**，仅在满足显式最小 `--bootstrap` 初始登记条件时建立无 delta 基线记录，绝不设无条件免 Hold 特权（`OP-09a`） |

## 二、五条施工总铁律

1. **主工作区零触碰与依赖闭包诚实重放**：全程在仓外独立工作树（`../Codist-clean`）操作，不在主工作区写任何临时文件或触发 `.git/index` 刷新（一律加 `git --no-optional-locks`）；从 WIP 提取补丁时必须核清真实 `import` 依赖闭包，绝不留下半截断裂模块，也绝不整包盲合 WIP。
2. **历史复核、当前健康与治理裁决三权分立**：历史已收口里程碑按当时签署的快照与锚定版本独立复核；今日工作树源码的任何违规由当前健康门禁（`arch check` / 当前 `closure check`）独立报红；历史遗留授权冲突、追认与孤儿产物单列进操作员治理队列，绝不与纯代码修复包混绑阻塞。
3. **AST 指纹防规避，单文件限期授权不越契约**：新门禁记录存量多语句行与吞异常的归一化 AST 指纹而非粗暴总数，堵死“删一加一”换位绕过；棘轮额度严格遵守现行 `AC-210` 单文件限期分配契约，不私造未立项的跨模块额度池，不做全仓格式化。
4. **静态可证才硬拦，不可判定归评审线索**：调 LLM 前的机器 `prescreen` 只对 **100% 静态可确定**的违规（确定性禁边 `import`、无重导出/变参/装饰器的确定性错调）执行硬阻断；凡遇动态属性、`*args/**kwargs`、装饰器包装或别名重导出，如实标记 `unsupported/warn` 交 Reviewer 结合消费者测试判定，宁可少拦绝不乱杀合法代码。
5. **修复机制本身，绝不用契约字段绕控制流**：遇到 `kind="repair"` 无差别停机等机制缺陷，正面修复状态机对“已有督导指引/授权”与“无指引待裁决”的判定逻辑，绝不教唆用 `kind="fix-only"` 去钻控制流空子。

## 三、分阶段原子包总览（5 阶段 × 16 个单责原子包）

工程量口径：`XS = 0.25–0.5 天`，`S = 0.5–1 天`，`M = 1–1.5 天`。代码包与治理裁决包彻底解耦，确保每个包单一职责、独立评审、独立回滚。

| 阶段 | 原子包编号与名称 | 类型 | 优先级 | 工期 | 前置依赖 | 单一交付目标 |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| **Stage 0 零写取证** | **OP-00 主工作区零写哈希盘点与干净 Worktree 基线固化** | 取证 | **P0** | XS (0.5d) | 无 | 仓外生成主工作区内容/diff SHA-256 清单与完整 WIP 映射表；建 `../Codist-clean` 固化基线红灯 |
| **Stage 1 主干与门禁止血** | **OP-01 恢复链真实依赖闭包重放与合并快检门** | 代码 | **P0** | M (1d) | OP-00 | 核清 `supervisor_resume/recovery_projection`（及必要 `ledger_time_view` 闭包）恢复导入；上线干净 checkout 快检 |
| **Stage 1 主干与门禁止血** | **OP-02 `review_channel` 去动态化与受测路径隔离引导** | 代码 | **P0** | M (1–1.5d) | OP-01 | 落地 `channel_argv_guard`（`adapters/domain`）与脚本式 `review_host`（`adapters/cli`）；重放 `F-02/F-12` 并修 POSIX 探针 |
| **Stage 1 主干与门禁止血** | **OP-03a 评审债去重、历史快照复核与当前健康分离** | 代码 | **P0** | S (0.5–1d) | OP-01 | `review_debt` 按图号汇总；历史收口按旧快照复核、现存源码违规报当前健康；修 `PROGRESS.md` 终态继承 |
| **Stage 1 主干与门禁止血** | **OP-03b 影响面候选推导、正式登记与解阻三步闭环** | 治理+门禁 | **P0** | XS (0.5d) | OP-01 | `impact prd-candidates` 只读取下限 → `impact record --write` 正式落盘 → 按授权通道解除真实 `hold` |
| **Stage 1 主干与门禁止血** | **OP-03c 历史治理悬案独立裁决队列（不阻塞代码包）** | 治理 | **P1** | S (0.5–1d) | OP-03a | 逐件核实裁定 `DRW-0050`、`DRW-0060`、`grant` 冲突、`PRD rev44` 追认及 6 份历史报告换行字节 |
| **Stage 1 主干与门禁止血** | **OP-04a `M10` 时区、列表 `target`、坏编码续扫与候选草稿隔离** | 代码 | **P0** | S (0.5–1d) | OP-01 | 重放 `closure` `now` 与时区日历日；修 `claims` 列表崩溃；`portability` 坏编码续扫；收紧正式图名正则 |
| **Stage 1 主干与门禁止血** | **OP-04b 篡改豁免强验与 `cases` 收口证据暂存隔离** | 代码 | **P0** | S (0.5–1d) | OP-01 | 修 `drawing.py:420` 豁免校验短路；隔离 `cases` 临时工作输出防误报 `E_HEAD_MISMATCH` |
| **Stage 1 主干与门禁止血** | **OP-04c `supervisor wait` 旧调用夹具清理与沙箱仓外 `TEMP`** | 代码 | **P0** | XS (0.5d) | OP-01 | 清理 `test_supervisor_budget:285` 等未传 `--timeout-s` 的过期调用/夹具；为 worker 沙箱配仓外可写 `TEMP/TMP` |
| **Stage 2 纪律与评审纠偏** | **OP-05 棘轮 v2（AST 指纹防规避 + 单文件二次分配修复 + 样板拆分）** | 代码 | **P0** | M (1–1.5d) | OP-02 | AST 指纹拦新增压行/吞异常、精准拦组件运行期篡改（`test_isolation` 整包白名单）；修单文件二次分配死口；试拆 1 处边界 |
| **Stage 2 纪律与评审纠偏** | **OP-06 编审角色去形式化与三级 `diff` 架构审查规约** | 规约+提示 | **P1** | S (0.5d) | OP-05 | 取消代码任务架构审查作文；落地 `roles/REVIEWER.md` 三档 `diff` 证据判据 |
| **Stage 3 架构牵引与插队实战** | **OP-07a 轻量架构导航注入（`code_evidence` 扩展）与确定性禁边硬拦** | 代码 | **P1** | S–M (1d) | OP-05, OP-06 | 在 `AC-186` 现有切片内补齐项目分层位置、复用入口与下游调用方；硬拦确定性禁边，符号/参数作评审线索 |
| **Stage 3 架构牵引与插队实战** | **OP-08a 修复图插队唤醒机制扶正与动态恢复原活动图闭环** | 代码+实战 | **P1** | M (1–1.5d) | OP-07a | 修 `wake.py:168` 有指引 `repair` 派发与 `push_repair` 锁内零在途复核；跑通首张修复图插队并动态恢复原活动图 |
| **Stage 3 架构牵引与插队实战** | **OP-07b 架构罗盘独立七段升级与高精度静态可证 `prescreen`（按需）** | 代码 | **P1/P2** | M (1–1.5d) | OP-08a | 视 `OP-08a` 实战效果升级 `arch-compass@1` 独立段；仅对 100% 静态可证错调升硬拦，其余标 `unsupported/warn` |
| **Stage 3 架构牵引与插队实战** | **OP-08b 依赖锥自动回归测试选择器（先观察后阻断）** | 代码 | **P1** | M (1d) | OP-08a | 先输出受影响测试候选与推导理由验证召回率，稳定后再切换为 `submit/close` 阻断门 |
| **Stage 4 外部赋能与M10收官** | **OP-09a 外部解耦与双里程碑跨图移交 E2E** / **09b M10B+0064 收口** / **09c M10C 三卡** | 演进 | **P1/P2** | 3×M | OP-08a/b | 09a 跑通双里程碑+移交+依赖锥回归外部样本；09b 收口地基与 M10B；09c 落地访谈/`inbox`/`fastlane@1` |

**首批批准施工边界**：首批仅启动 **Stage 0（`OP-00`）→ Stage 1 代码包（`OP-01`、`OP-02`、`OP-03a`、`OP-03b`、`OP-04a/b/c`）→ Stage 2（`OP-05`、`OP-06`）→ Stage 3 首轮验证（`OP-07a`、`OP-08a`）**。`OP-03c` 与 `portability` 存量 113 处历史命中清理作为并行治理队列推进，**不充当首批代码止血包的硬阻塞前置**。

## 四、核心原子包细致施工规格与防坑约束

### OP-00：主工作区零写哈希盘点与干净 Worktree 基线固化

* **修正后严格只读协议**：
  1. 先在仓外建立干净工作树与证据目录：`git worktree add ../Codist-clean -b fix/mainline-stabilization 2246982d25847e6772893d561e75bcba52f85963` 及 `mkdir -p ../Codist-clean/.evidence`（确保 `.evidence/` 不入 Git）。
  2. 从 `../Codist-clean` 运行只读 Python 脚本扫描主工作区（调用 `git --no-optional-locks status --porcelain=v1 -z` 与 `git --no-optional-locks diff HEAD`，计算主工作区全部已修改/未跟踪文件的 SHA-256），结果直接写入 `../Codist-clean/.evidence/main-wip-manifest.json`。**主工作区不产生任何新文件，不刷新 `.git/index` stat。**
  3. 在 `main-wip-manifest.json` 中逐项核实登记**完整 WIP 已修清单（严禁后续包重复重新设计）**：
     * `supervisor_resume.py`、`supervisor_recovery_projection.py` 及其对 `ledger_time_view.py` 的真实导入依赖链（对应 `S-01`）；
     * `closure.py:1346-1350` 对 `M10` 收口 `now` 的传递修改（剥离未完锁内时间视图部分，提取最小独立补丁）；
     * `supervisor.py:61-62`（核实公共基线已要求 `wait --timeout-s`，重点盘点 WIP 中已更新的测试/调用方）；
     * `ARCH-0001.md:1504-1506`（WIP `rev75` 对 `submit.py` `720` 行棘轮锚点的调整记录，供 `OP-05` 对照）；
     * `ratchet_inputs.py`（目录存在但 `current.jsonl` 缺失时抛 `E_SEGMENT_TAMPERED`）；
     * `review_channel.py:1053-1057`（`F-02` 128 条目扫描上限与 `F-12` 256 运行态表淘汰实现及测试）。
* **准出验收**：再次重算主工作区文件哈希与 `git --no-optional-locks diff HEAD` SHA-256，与盘点前 **100% 相等**；`../Codist-clean/.evidence/baseline-probes.json` 完整记录 `2246982d` 初始探针真实退出码。

### OP-01：恢复链真实依赖闭包重放与合并快检门

* **解决 `S-01` 依赖冲突的精确步骤**：
  1. **首选匹配公共基线版本**：先检索本地 reflog、分支或双机交接备份，查找在引入 `DRW-0064`（`ledger_time_view`）之前与 `ARCH-0001 rev74` 匹配的 `supervisor_resume.py`、`supervisor_recovery_projection.py` 及配套恢复测试版本。
  2. **备选最小依赖闭包提取**：若仅存在当前 WIP 版本（`supervisor_resume.py:13` 与 `supervisor_recovery_projection.py:11` 直接导入 `ledger_time_view`），严禁硬删导入留半截坏码，而是显式将 `ledger_time_view.py` 及其单测纳入最小依赖闭包，逐条验证其在 `REQ-210` 未正式切换前**严格保持现行账本事件读取语义**，并按 `AC-210 c5` 正规登记 `arch.module.provisional`（挂既有 `ledger / domain` 或 `io` 层），绝不手改 `ARCH-0001.md` 机器块。
  3. **上线干净 Checkout 合并快检门**：在隔离副本校验官方模块全可导入、`ARCH` 中 `status=="existing"` 文件全存在、活动图 pins 与注册快照可解析、`ledger verify --full` 退 `0`；配 1 个删文件负例证明快检有效。其他独立历史红灯不在本包混修。

### OP-02：`review_channel` 去动态化与受测路径隔离引导

* **消除 `W-03` 层级歧义与 `S-Pre2` `-I` 隔离盲区的精确规格**：
  1. **唯一组件与层归属（符合 `codist/arch@4` 单值约束）**：
     * `src/codist/channel_argv_guard.py`：`component = "adapters"`，`layer = "domain"`（纯内存 `argv` 安全校验与配置摘要计算，零磁盘 I/O、零 `argparse`）；
     * `src/codist/review_host.py`：`component = "adapters"`，`layer = "cli"`（宿主评审子进程独立引导入口）。
  2. **解决 `python -I` 找不到受测 `codist` 的启动协议**：
     * 严禁裸用 `(sys.executable, "-I", "-X", "utf8", "-m", "codist.review_host")`（在 `-I` 隔离模式下 Python 忽略 `PYTHONPATH` 与当前目录，源码未装入系统 `site-packages` 时必报 `No module named codist`，已安装时更会误加载旧版包而非受测 `code_root`！）；
     * 统一采用**受测脚本绝对路径引导**：`(sys.executable, "-I", "-X", "utf8", str(Path(code_root) / "codist" / "review_host.py"), str(code_root), ...)`；在 `review_host.py` 顶部显式校验 `code_root` 目录合法性后执行 `sys.path.insert(0, str(code_root))`，导入 `codist` 后立即断言 `Path(codist.__file__).resolve().is_relative_to(Path(code_root).resolve())`，从根源杜绝跨版本串包。
  3. **删除全部动态拼装与运行期篡改**：移除 `review_channel.py:812-850` 的 `_EXEC_DIGEST_SRC`、`_UNSAFE_ARGV_SRC`、`exec(...)`、`_install_inproc_hooks()` 及 `_host_review_cmd` `boot` 字符串；改为显式参数/回调注入；同步重放 WIP 已实现的 `F-02/F-12` 补丁并修复 POSIX 下 `doc_review` 探针与全败分支 `--at` 透传。
* **准出验收**：新增金丝雀单测（在临时 `code_root` 放带唯一标记的副本并在 `-I` 模式下启动 `review_host.py`，证明 `100%` 命中受测 `code_root` 而非宿主环境）；`test_review_channel`、`test_review_bridge`、`test_doc_review_run` 全绿。

### OP-03a / OP-03b / OP-03c：关闭链诚实分流、影响面三步闭环与独立治理队列

* **`OP-03a`（纯代码包：去重、历史/当前分流与进度表修复）**：
  1. `review_debt.py:1050-1055` 按唯一 `drawing_id` 汇总输出，详情保留受影响 `revision` 列表，消除单图刷屏。
  2. **严格区分“历史收口复核”与“当前仓库健康”**：
     * `closure check --milestone <M>` 面对已具备合法 `docs/closure/<M>.json` 与 `milestone.closed`（且未重开）的历史里程碑时，按当时签署的快照、图集与当时锚定的 `ARCH` 版本做历史完整性复核，不被后续新图未登债务或后续 `ARCH` 分层演进连坐打红；
     * 若历史图纸关联的**当前工作树生产源码**在现行 `ARCH` 下存在真实越层（如核查 `DRW-0022` 相关现存模块），由当前全局门禁 `codist.arch check` 与当前在研里程碑门禁作为**今日健康问题**独立报出并立项修复，绝不混同篡改历史收口结论。
  3. 修复 `plan_render.py` 历史已收口里程碑下图纸与 REQ 的终态继承显示，执行 `codist.plan --write` 使 `plan --check` 退 `0`。
* **`OP-03b`（门禁数据闭环包：影响面候选 → 登记 → 解阻三步法）**：
  1. 第一步（只读推导）：运行 `codist.impact prd-candidates --root .` 与 `codist.impact diff` 获取机器候选下限；
  2. 第二步（正式登记）：通过 `codist.impact record ... --write`（`impact.py:440-462`）生成合规影响面记录，严禁手改 JSON；
  3. 第三步（核实解阻）：运行 `codist.impact status --root .` 核查 `hold` 状态，若仍为 `hold=True`，定位具体阻断项并按对应解阻通道与操作员授权消除阻断，直至 `codist.impact check --root .` 稳定退 `0` 后纳入合并快检。
* **`OP-03c`（独立治理决策队列：不阻塞 Stage 1–3 代码包推进）**：
  * 将 `DRW-0050`（恢复正本或作废孤儿快照）、`DRW-0060` 里程碑归属、`codist.grant list` 历史冲突授权、`PRD rev44` 操作员追认、`DRW-0056/0058..0064` 真实评审/债务挂账、以及 `test_arch_rubric` 6 份历史报告 Git blob 换行核对，整理成带 A/B 选项与可复制工具命令的**操作员裁决清单**逐件清账。

### OP-04a / OP-04b / OP-04c：按职责拆分的纯逻辑、证据隔离与沙箱超时止血

* **`OP-04a`（时间/输入/编码逻辑小包）**：
  1. 重放 WIP 对 `closure.py` `M10+` `now` 传递的最小修复（剥离未完时间视图耦合），并补齐 `closure.py:1331` `arch_impact.verdict_day(now, None)` 本地时区日历日归一化与 `test_arch_unblock` 单测；
  2. 在 `claims_check.py:112-123` 普通路径统一归一化字符串/单元素列表 `target`，非法形态报 `E_CLAIM_SHAPE` 不崩溃；
  3. 在 `portability.py:262-268` 捕获坏编码报 `E_PORT_ENCODING (exit 2)` 并继续扫描其余文件；移出 `run/investigations/ch-full-suite.out` 并 `.gitignore` `run/`（注：真实 `git ls-files` 扫出的存量 113 处命中转入并行脱敏/核实清单，先确保扫描器本身不崩溃且新增提交零新增泄漏，不作首批硬阻塞卡点）；
  4. 收紧 `prd_revision.py:141` 图名匹配为 `^DRW-\d{4}\.md$` 并移走候选草稿。
* **`OP-04b`（豁免与收口证据隔离小包）**：
  1. 修复 `drawing.py:420` 传入 `waiver_seq` 时优先执行 `_verify_drawing_waiver` 强抛 `LedgerError(E_LEDGER_SCHEMA)`；
  2. 复现并隔离 `closure.py:1132` 执行 `cases` 时 `setup -> case` 共享的临时输出目录，消除对合法临时日志误报 `E_HEAD_MISMATCH`，同时确保篡改受保护契约/源码输入仍 100% 退 `3` 拒绝。
* **`OP-04c`（`wait` 过期调用清理与沙箱 `TEMP` 小包）**：
  1. 鉴于 `supervisor.py:62` 已强制 `--timeout-s required=True`，全局排查仓库与测试夹具中残留的旧无参 `wait` 调用（如修复 `tests/test_supervisor_budget.py:285-292` 传入 `--timeout-s 1` 并核对内部调用链无 `None` 漏网）；
  2. 重放/配置 `worker` 沙箱执行环境的**仓外独立可写 `TEMP/TMP` 目录**（严禁设在仓内子目录以免 `agents_config.project_root` 向上回溯误绑真仓）。

### OP-05 & OP-06：AST 指纹棘轮 v2、单文件额度修复与编审去形式化

* **`OP-05` 精准防误伤与防换位绕过规格**：
  1. **动态执行与运行期替换精准封堵**：
     * 将 `src/codist/test_isolation.py` 整文件（含 `L115-116` `setattr(os, ...)` / `Popen.__init__`、`L122` `exec(compile(...))`、`L142` `sys.modules`）列入显式审计白名单，并写专属单测锁死其允许使用的原语集合；
     * 对其余全部 `src/codist/*.py` 生产模块：AST 禁止 `ast.Call` 调用内置 `exec` / `eval`（不误杀 `compile(..., "exec")` 字符串常量），并禁止修改 `sys.modules[...]` 属性或跨模块覆写 `codist.*` 已导入类/函数属性（精准封死 `ChannelAdapter`、`review_report`、`agents_config` 等猴子补丁）。
  2. **AST 结构指纹基线阻止“删一加一”压行**：
     * **新建模块**：多语句同行（`;`）与 `except Exception: pass` 必须为 `0`；
     * **存量模块**：基线文件按模块记录每处存量多语句行与裸吞异常的**归一化 AST 节点结构指纹多重集**（剥离行号，保留语句类型与目标标识符骨架）。删除存量分号使集合缩小合法通过；凡出现基线多重集中不存在的新多语句行指纹或新吞异常指纹，即使全文件分号总数未增，也立即报 `E_ARCH_SEMANTIC_RATCHET`（exit 2）阻断！
  3. **严守 `AC-210` 修复单文件二次分配死口（不造跨模块池）**：修复单文件在合规上限内无法第二次申请 `ratchet.allocated` 的死锁；利用现行 `AC-210` 单文件限期授权机制，完成 1 处真实责任边界拆分样板（如 `VerifiedLedgerReader` 迁回 `ledger` 组件的 `ledger_reader.py`，或 `submit.py` 拆出收据核验子模块，配齐 `R15` 接缝测试）。
* **`OP-06` 编审去形式化**：取消普通代码任务手写架构审查作文；落地 `docs/roles/REVIEWER.md` 三档 `diff` 判据（禁边/第二写点阻断、破公共消费者契约阻断、风格体量仅记建议）。

### OP-07a -> OP-08a -> OP-07b -> OP-08b：先轻量验证插队闭环，再按静态确定性升级硬拦与自动选测

1. **`OP-07a`（首版轻量架构投影 + 确定性禁边硬拦）**：
   * 不改 `PRD` schema、不强上双模块重工程：先将 `worker_prompt.py` 中非核心拼装辅助函数小幅外提腾出 30 行余量，直接在现有 `worker_prompt.code_evidence()`（完全符合 `AC-186 c3`“含关联 REQ/AC 与所属 ARCH 模块约束，不含其他任务正文”）中补入三项紧凑权威数据：**① 全局层序与当前模块坐标；② 相邻允许依赖层的既有可复用入口模块与公开函数名列表；③ 依赖当前模块的下游生产调用方路径**（保持 `supervisor preview` 与实际派工一致）。
   * 调 LLM 前 `prescreen` 首版**仅硬拦 100% 静态确定的越层/禁边 `import`**；AST 扫描到的疑似不存在邻居符号、疑似参数个数不匹配、疑似同组件重复 API 统一写入 `code_facts.architecture_hints` 交给 Reviewer 结合消费者测试复核，零误拦风险。
2. **`OP-08a`（扶正修复派发控制流 + 跑通首张修复图动态恢复闭环）**：
   * **正面修复 `supervisor_wake.py:168`（拒绝用 `fix-only` 钻空子）**：修正 `L168` 对 `repair` 任务的一刀切停机逻辑——当 `dispatch/<target>/task_guidance.md` 已就位或具备显式督导修复派工授权依据时允许正常派发，仅在无指引/待人工裁决时停机；任务选用 `fix-only` 还是 `repair` 严格按图纸业务语义决定，绝不借 `kind` 绕控制流。
   * **补齐 `supervisor_queue.py:353-364`（`push_repair`）锁内零在途复核**：在持锁状态下核验无主轮/`adhoc` 在途写入、无未决 `hold`、活动图与修复图 pins 合法。
   * **动态恢复原活动图（不写死 `DRW-0064`）**：先用离线假 worker / 假评审夹具跑通“激活修复图 → 派工 → 受理 → 关图 → 从账本与队列动态恢复原被抢占活动图仅一次”；随后选 1 个真实独立小缺陷出首张真实修复图（在图内显式列清需跑的消费者回归测试；执行时以当时 `codist.next` 与账本的真实活动图为准，若当时活动图确为 `DRW-0064`，切换前先按 `dispatch/M10/design-m10c-foundation.md:19` 核验 `REQ-210` 生效边界与写链安全）。
3. **`OP-07b`（按实战反馈升级七段独立罗盘与静态可证硬拦）**：
   * 在 `OP-08a` 跑通验证后，若仍出现跨模块盲猜签名，再按正规流程扩展 `arch-compass@1`（`<= 6 KiB` 固定七段、`source_fp` 漂移防线）；
   * 若将符号存在性或 `arity` 升级为调 LLM 前硬拦，必须严格执行**静态可判定三前提**：① `import` 目标无动态 `__getattr__` 且不在 `__all__` 动态重导出链上；② 目标 `def` 无装饰器改写签名且无 `*args / **kwargs` 变参（或调用完全越出确定性 `[min_pos, max_pos]` 闭区间）；③ 调用点无 `*star` 解包。凡任一前提不满足，一律输出 `status="indeterminate"` 仅作告警，绝不硬拦；重复 API 永远只给 Reviewer `finding`。
4. **`OP-08b`（独立依赖锥测试选择器：先观察后阻断）**：
   * 独立立项：利用已注册 `ARCH` 模块依赖图 + `impact_cone` 推导反向依赖测试集与选择理由；第一阶段在 `submit` / `close` 仅记录候选列表与漏跑对比日志（Advisory 模式），经真实任务与变异测试证明无漏选、无全仓误扫后，第二阶段再切换为强制复跑阻断门。

### OP-09a / OP-09b / OP-09c：拆分后的外部多里程碑 E2E 与 M10 收官三包

* **`OP-09a`（外部项目解耦 + 双里程碑跨图移交与回归 E2E，工期 M–L）**：
  1. 复用 `.codist/agents.json` 配置 `project_name` 与 `source_roots`，清除 `src/codist`、`reqdiscuss/codist` 等自举硬编码；补齐 `next --root`、`init --root` 与公开入口转发。
  2. **首版无前序基线（`rev1`）严谨校验**：无前版 base 时不计算 delta，改为按**首版全量范围核验 PRD 全量 REQ 均被 ARCH 组件覆盖**，仅在满足显式最小 `--bootstrap` 初始登记契约时建立基线记录，绝不把 `(rev1, rev1)` 设为免检后门；支持首版全 `planned` 模块注册并在里程碑收口时强制验真落盘。
  3. 打通文档评审作者通道配置与确认块哈希顺序/版本化绑定。
  4. **升级外部样本项目 E2E 验收标准（2 里程碑 × 2 图纸 × 跨图移交 × 依赖锥回归）**：
     * **M1（`DRW-0001`）**：T01 交付核心共享计费/校验规则模块 `rules.py`，T02 交付 CLI 消费 `rules.py`，完成 M1 独立评审与 `closure confirm` 收口；
     * **M2（`DRW-0002`）**：T01 通过正式 `HANDOVER` 接管共享模块 `rules.py` 写权并演进分档规则，T02 新增报表模块消费新规则——全程验证 Worker 罗盘正确提示 `handover` 与下游 CLI 调用方、依赖锥选择器自动命中并复跑 M1 的 `test_cli.py` 回归测试、最终完成 M2 收口（全程 0 手改账本、0 源码打洞）。
* **`OP-09b`（`DRW-0064` 地基交付与 M10B 正式收口，工期 M）**：在主干与门禁稳定后，按已注册范围完成 `DRW-0064`（`REQ-210` 单调可见账本、`REQ-211` 谱系止损）及 M10B 剩余 `REQ-187 / REQ-206` 出图交付，正式完成 `M10B` `closure confirm`。
* **`OP-09c`（M10C 小白三卡体验与收官，工期 M–L）**：按序落地 `REQ-183`（`fastlane@1` 需求简易修订，严禁变代码后门）、`REQ-189`（设计阶段 `adhoc` 派工）、`REQ-191`（统一错误封套与 `TROUBLESHOOT.md`）、`REQ-194`（教学遥测）、`REQ-200`（选择题式需求访谈引导）及 `REQ-199`（`codist inbox` 手机适配三类人话决策卡），完成 `M10C` 正式收口。

## 五、分阶段干净环境验收命令集（已修正互斥参数与隔离模式协议）

每个原子包在 `../Codist-clean` 干净工作树实跑留证，严禁混用互斥参数：

```bash
# 0. 主工作区零触碰核验（在 ../Codist-clean 执行，输出全在仓外 .evidence/）
git -C ../Codist --no-optional-locks diff HEAD | sha256sum

# 1. OP-01 主干恢复与导入快检（退 0）
python -X utf8 -m codist.supervisor --help
python -X utf8 -m codist.supervisor dry-run --ticks 1
python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
python -X utf8 -m codist.ledger verify --full

# 2. OP-02 宿主评审隔离路径金丝雀与通道套件（退 0，证明 -I 模式加载受测 code_root）
python -X utf8 -m unittest tests.test_review_channel tests.test_review_bridge tests.test_doc_review_run

# 3. OP-03a/b 评审债去重、影响面三步闭环、进度与历史/当前分流复核
python -X utf8 -m codist.impact prd-candidates --root .
python -X utf8 -m codist.impact check --root .
python -X utf8 -m codist.plan --check
python -X utf8 -m codist.review_debt check --root .
python -X utf8 -m codist.closure check --milestone M1 --now 2026-12-06T09:00:00+00:00
python -X utf8 -m codist.closure check --milestone M5C --now 2026-12-06T09:00:00+00:00
python -X utf8 -m codist.closure check --milestone M7B --now 2026-12-06T09:00:00+00:00

# 4. OP-04a/b/c 便携性扫描（注意：--all 与 --paths-from 严格二选一！）
# 场景 A：Git 工作树直接扫 tracked 文件集
python -X utf8 -m codist.portability check --all --root .
# 场景 B：无 .git 导出副本显式传路径表（不带 --all）
python -X utf8 -m codist.portability check --paths-from ../.evidence/tracked-files.txt --root .

# 5. OP-04/05 核心逻辑、豁免、隔离白名单与棘轮指纹回归
python -X utf8 -m unittest tests.test_m10_waiver tests.test_arch_unblock tests.test_supervisor_budget tests.test_m10_ratchet
```

## 六、十二条执行红线（终审锁死）

1. **不在主工作区写任何文件或跑带锁 `git status`**（证据一律落 `../Codist-clean/.evidence/`，比对内容与 diff 哈希）。
2. **不脱离依赖闭包半截拷文件**（`supervisor_resume` 对 `ledger_time_view` 的真实依赖必须成套闭环）。
3. **不在 `python -I` 模式下裸用 `-m codist.review_host`**（必须按受测 `code_root` 脚本路径引导并断言 `codist.__file__`）。
4. **不写二选一或混合的模块归属**（每个新模块严格唯一 `component` + 唯一 `layer`）。
5. **不把历史治理裁决与纯代码修复绑进同一提交**（`OP-03c` 与存量 113 处泄漏清理独立推进，不卡止血包）。
6. **不拿全局 `sys.modules/setattr` 禁令误伤 `test_isolation.py`**（隔离器整文件白名单审计，精准封堵业务组件运行期替换）。
7. **不只比对文件分号总数**（用归一化 AST 语句结构指纹阻断“删一加一”新增压行）。
8. **不越过 `AC-210` 私造跨模块增长池**（本轮只修单文件二次分配死口并沿用单文件限期授权）。
9. **不对静态不可判定的动态签名/`*args`/装饰器乱做硬阻断**（`100%` 静态可证才硬拦，其余标 `unsupported/warn`）。
10. **绝不借 `kind="fix-only"` 充当绕过 `kind="repair"` 停机的控制流后门**（正面修复 `supervisor_wake.py:168` 有指引/授权判定）。
11. **不把恢复目标硬编码为 `DRW-0064`**（动态读取被抢占活动图并先验 `REQ-210` 边界）。
12. **不用单里程碑弱 E2E 交差，也不给首版 `(rev1, rev1)` 开无条件免检特权**（外部 E2E 必测双里程碑+移交+依赖锥回归；首版无 base 按全量范围验覆盖）。