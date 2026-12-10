# DRW-0064/T01 全写入口统一收敛根治方案调查（agy carbon high）

你是独立只读调查 worker。本班职责：调查 Codist 全部写入口的统一收敛方案，给出可执行、可审查、尽量合法的根治方案。你不写代码、不改测试、不改文档、不写 Git、不派工、不请求 HostReview、不启动子代理。最终回复就是完整调查报告；不要创建或覆盖任何文件。

**工具边界**：只允许文件读取、目录列举与文本搜索（如 `read_file`、`list_dir`、`grep_search`）。禁止调用 `run_command`、Bash 或任何命令执行工具，包括 Python、Git、测试、探针与 `codist.next`。若需要的证据只能通过命令取得，把它列为“待督导复跑验证”，不得绕过权限限制。

## 1. 权威输入与当前事实

必读：

1. `AGENTS.md` 与 `docs/roles/SUPERVISOR.md`、`docs/roles/WORKER.md`、`docs/roles/REVIEWER.md`。
2. 操作员指定统一计划 `docs/codist_optimal_remediation_plan.md`（SHA-256 `29d007a5fda88a68b783f79e9faf77ea09a16c68af1d6b0bcc385d8b7d9d7746`）。它是重要输入，但必须结合当前真实代码与本轮问题重新判断，不得机械照搬。
3. 本轮授权 `dispatch/M10/operator-authorizations.md` 的 2026-12-10T01:47:51+08:00 节。
4. 第四次修复裁决 `dispatch/DRW-0064/T01/adjudication-fourth-bounded-repair.md`。
5. 本轮硬止损证据 `run/workers/e7d44c2abcd34ce39af1481a090860d5/blocked.md`、`r4-readonly-probes.out`、`r4-zero-drift-audit.out`。
6. 前两次独立调查 `dispatch/M10/investigation-t01-hostreview-r3.md` 与 `dispatch/M10/investigation-t01-hostreview-r3-agy.md`。
7. 最近正式报告 `reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json`。
8. 当前图纸 `drawings/DRW-0064.md`、PRD rev53 的 REQ-210/AC-236、ARCH rev75，以及 `ledger_time_view.py`、`ledger_store.py`、`dispatch.py`、`supervisor_wake.py`、`review.py`、`grant.py`、`review_channel.py`、`activation.py`、`drawing.py`、`submit.py`、`registration_transaction.py`、`supervisor_preview.py`、`review_debt.py` 和现有相关测试。

当前事实：

- T01 尚未受理，PR #6 未更新、不合并，T02 未授权。
- 第四次实施在动代码前触发硬止损：worker 报告 F-01–F-04 之外另有 8 处独立生产缺陷，其中 7 处在本轮 8 路径外、5 处在现有 30 路径累计包内；F-03 还与禁改 `review_channel.py` 的物理全链子门冲突。
- 本轮零代码改动，提示词链接化未实施，本次官方 HostReview 未派发。
- F-05/C-01 原红证仍缺。操作员本次暂时授权绕过历史证据与工程严谨性缺失，但不得伪造、倒填或冒充。
- 共同根因：业务前件、幂等/后缀判定、写盖章、写后结算与文件副作用没有强制消费同一把锁内的可见视图；手工入口清单与 AST 门无法闭环。

## 2. 调查目标

给出“全部写入口统一收敛”的根治方案，而不是再列一份更长的手工修补清单。方案必须回答：

1. 哪些生产入口会写账本、写文件、改债务/报告/提示词/注册表或产生其它外部副作用？
2. 如何用一个或少数明确的写门禁/事务边界，统一保证：锁、可见前缀、物理后缀、前件、幂等、CAS、单次读钟、写盖章、写后可见性、副作用顺序与失败恢复？
3. 如何迁移现有入口，避免“中央门禁存在但旧旁路仍可写”的双轨假象？
4. 如何用真实入口测试与机器可证门禁覆盖所有写入口，而不是只测辅助函数？
5. 如何兼容生效前历史账本、显式 `--at`、旧公开 API、旧测试与旧回放？
6. 如何与 `docs/codist_optimal_remediation_plan.md` 的 OP-00–OP-09 对齐：哪些保留、哪些修改、哪些被本根治方案吸收、哪些应延期？
7. 合法路径是什么？若合法路径不可行，最小且显式的 Codist 规则绕过是什么，需要何种授权、如何留痕、如何回滚？

## 3. 必须交付的内容

### A. 全写入口清单

给出一张机器可复核的入口登记表，至少覆盖：

- 直接或间接调用 `Ledger.append` 的模块；
- `ledger_store.py` 的公开写方法；
- `registration_transaction.py` 的注册写链；
- dispatch、supervisor、review、grant、drawing、activation、submit、closure、review_debt、adhoc、handover、resume/recovery 等写入口；
- 会写 `reviews/**`、`dispatch/**`、`arch/**`、`prd/**`、`drawings/**`、`docs/**` 或其它副作用的入口；
- CLI、公开 Python API、常驻循环、恢复路径、干跑路径与测试夹具写链。

每行至少写：入口、生产位置、写类型、当前锁点、当前视图来源、前件来源、幂等键、CAS、时间来源、写后验证、副作用、风险等级。

### B. 目标架构

提出唯一权威的写门禁/事务设计，明确：

- 新模块或现有模块归属、单一 component/layer；
- 锁边界与禁止跨网络 await；
- `visible` 与 `physical` 的同时消费和分类后缀规则；
- 前件计算、幂等判定、CAS、读钟、盖章、写后验证的唯一顺序；
- 文件副作用与账本事实的原子性或补偿协议；
- 旧入口迁移与退役顺序；
- 公开 API 兼容层如何做到“兼容但不绕过门禁”；
- 禁止动态 monkey patch、禁止旧入口直写 `Ledger.append` 的机器检查。

### C. 分阶段实施方案

给出可独立评审、独立回滚的原子批次。每批写清：

- 目标与根因；
- 修改/新增文件；
- 迁移哪些入口；
- 真实红测、绿测、重入/屏障/并发测试；
- 行数与架构棘轮处理；
- 兼容与回滚；
- 准出条件；
- 是否依赖图纸/ARCH/PRD/plan 变更。

优先考虑 Strangler 渐进迁移：先建立唯一写门禁，再逐族接管入口，最后封禁旧直写路径。说明如何避免长期双轨。

### D. 与统一计划的对照

逐项说明 OP-00–OP-09 与本方案的关系：保留、修改、吸收、延期或否决，并给理由。特别评估 OP-01/02/05/08a 对本次写入口收敛的帮助，以及 OP-09b 的 DRW-0064 收口顺序是否需要调整。

### E. 合法性与绕过矩阵

对每个关键动作给出：

- 当前 Codist 规则/合同；
- 是否可合法完成；
- 合法路径与代价；
- 若不可合法，最小绕过点、授权类型、留痕方式、风险与回滚；
- 是否影响 PRD/ARCH/图纸/pin/账本/评审/PR #6。

操作员已明确：尽量合法；不合法也可以；确定方案可行时可直接绕过 Codist 规则。但方案必须把绕过写得显式、可审计，不能把绕过伪装成合规。

### F. 历史证据与工程严谨性缺失处置

- C-01/F-05 原红证缺失如何登记为 operator-waived；
- 哪些工程严谨性缺口可临时降级为债务，哪些安全底线不能绕；
- 不伪造、不倒填、不把当前绿输出冒充历史红证；
- 后续补证或技术债清偿条件。

### G. 验收与止损

给出最终验收命令/测试矩阵、P0/P1 清零标准、旧 finding 不复发标准、新旁路零遗漏标准，以及出现哪些信号必须停止。

## 4. 输出格式

用中文，结论先行。报告建议结构：

1. 结论与推荐路径；
2. 已证实事实与根因；
3. 全写入口清单；
4. 目标架构；
5. 分批实施与迁移；
6. 与 OP-00–OP-09 对照；
7. 合法性/绕过矩阵；
8. 证据豁免与债务；
9. 验收与止损；
10. 仍需操作员拍板的 A/B（最多三项，给推荐）。

不要只给抽象原则；要给文件级落点、入口级迁移、测试级证据和可执行顺序。不得声称已经实施或已经验证未运行的事情。
