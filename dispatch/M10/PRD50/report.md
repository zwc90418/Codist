# M10 首图前置修复 A2：PRD rev50 注册收据

STATUS: completed

PRD rev50 → ARCH rev51 → plan rev34 已登记。八道收尾门禁均退出 0。三份新占位只用于登记；旧占位保留。本轮未出图、未独立评审、未放行首图。

## r2 六处修订

| 回归 | 机器块字段 | 本轮覆盖及后续责任 |
| --- | --- | --- |
| F1／原 P1-2 | REQ-187.statement、AC-213.criterion c2/c4/c6 | 一般门由 M10A 实现任务落地并注册后切换；此前沿用 REQ-100，不造 supersedes 字段。首图现在仍须在注册前取得绑定正文 SHA-256 和字节数、覆盖当版全部 201 REQ／227 AC 的独立 review@2，不能用占位或增量报告。 |
| F2／原 P1-3 | REQ-201.statement、AC-227.criterion c1/c6 | 更正现行四个必填键与 object 精确键集。后续交付 ledger_shapes 四类闭集的可选 scope，ledger_core 同步校验；撤销 ID 取目标 grant.recorded 的 seq 十进制字符串，只撤一份，旧路径只读兼容。 |
| F3／原 P1-5 | REQ-190.statement、AC-216.criterion c3/c5 | 正名 BLOCK_NO_ROUTE；约定从 ledger_shapes 校验的显式 block_code_table 字段读取 flow_model 版本常量。@1 恰为八码，仅 @2 收第九码；不从任务字段推断。 |
| F4／原 P1-7 | REQ-198.statement、AC-224.criterion c4 | git show --stat 核对四批：511a7d14 M9 收口（closure、replay-basis、teaching），11ced7f9 账本（ledger/current.jsonl），87e85b7c src+tests（closure.py、test_closure_replay_basis.py 等），542d4bb3 dispatch 证据（DRW-0045/T01/report.md 等）。由督导完成，不由 worker 补做，不用 M10 注册批次代替。 |
| F5／原 P1-8 | REQ-183.statement、AC-209.criterion c1/c6 | 授权前必须在本包追加讨论小节；新锚点或明确复用的同包锚点须判定到本次 REQ 并写入 source_refs。包外旧引用不算。sources 只认带理由、保留回指的 prd→retired 同级窄例外，降级拒绝不变。 |
| F6／P2 原 9 回归 | REQ-184.statement、AC-210.criterion c2/c5 | 恢复额度按生效 arch.line_limit；默认 400 的 +50%=200 行，不取文件已有行数。新模块只准挂既有层并记 provisional，不得借临时映射增层、换层。历史固定 400、非豁免下界及 REQ-27 原合同保留。 |

用 rev49 Markdown 与 rev50 逐字节对比，并用注册快照的规范摘要复算：总数 201 REQ／227 AC；195 REQ／221 AC 逐字不变；六组只改 statement／criterion，原 case 命令与来源回指不变。ARCH 除 revision、PRD pin 与确认外机器块相同，棘轮父子快照字节相同。Plan 只改两枚 pin，15 个里程碑的规模、分配和依赖不变。

不在本轮：原 1 的全版独立评审由督导组织；原 4／6 的图纸写集、DRW-0048 重钉与独立干跑归图纸侧；原 9 已关部分、原 10／11 不重开。Plan 按指令保留 REQ-187 的 M10B 归属；切点所需的 M10A 一般注册门实现任务须由督导在施工图中明确衔接，不能以本次登记或 M10B 计划 pin 视为已生效。

## 门禁输出

| 命令（Python 3.12，-X utf8） | 退出码 | 输出摘要 |
| --- | --- | --- |
| codist prd check prd/PRD-0001.md | 0 | 0 阻断；109 条 E_PRD_CONTRACT_DEBT、87 条 E_AC_UNREACHABLE 存量 warning。后者不是已验收证据。 |
| codist arch check --placeholder arch/ARCH-0001.md | 0 | 仅 W_ARCH_BUDGET_UNCALIBRATED。 |
| codist milestones check --now 2026-11-29T23:16:24.042191+08:00 | 0 | 无输出。 |
| codist plan --check | 0 | docs/PROGRESS.md 与派生结果一致。 |
| codist ledger verify --full | 0 | 无输出。 |
| codist sources check | 0 | codist：全部章节都有判定。 |
| codist claims check --strict | 0 | 无输出。 |
| codist.impact_cone check --pair PRD-0001.rev50__ARCH-0001.rev51 | 0 | impact@2 校验通过；minor、complete，41 图／34 任务／81 模块逐项有据，无直接命中的已注册图。 |

重签、PRD/ARCH 注册、impact_cone record、milestones confirm（通道① minor）及 plan --write 均退出 0。Windows 的 py launcher 未发现已安装解释器；本轮统一直接调用已安装的 Python 3.12.9 并加 -X utf8。事件、占位与命令时间取真实墙钟，未倒填。

## 账本与 Pin

| seq | 事件 | 事件 hash |
| --- | --- | --- |
| 1298 | prd.resigned | 0862202c737e1488c144eb49b5241939c6984c1d2a2618114a858290eb0c97ec |
| 1299 | prd.registered rev50 | b78b05abed7c38e56bc42a0fc5c44a84b83db8a4d83ff84b7d2f29ab6fa02ab4 |
| 1300 | grant.recorded，目标 ARCH rev51 | 2a17b21bda70937b03412b9099ab7eba6a33f3fcf279fbde7f62e91f4093ec3f |
| 1301 | arch.registered rev51 | 48fa9ca25e003003d7e2468243dbc10f8b482cc6089da5eb2e719518df3edf15 |
| 1302 | milestones.confirmed plan rev34，HEAD | d1d0ef1c0c260f5d5e69ed65427bba20e5403ff55fe61e84ab8c70222fb0c308 |

- PRD 内容 hash：80932ec424990efd426b1860854da3ccac3380281c031cf5b57d75b5412b920f。
- ARCH 内容 hash：ee985ddfd8ba3e0acf971091ff307c8c5c60189f4bddc03a92236645275257a6。棘轮授权 reason 由 arch_ratchet._reason 生成，父 SHA-256 与新快照相同、changes=[]。
- Plan 摘要：ed27b1582a00beaf84dc48a7d23cb3e8b3cbb3644b4be1559d1c366092a26be7。
- 影响面文件 SHA-256：36b720194cedab1ab31476d7e9330b6e6c0eb8c93c329e09b09e40abba7a8403。

## 写集核对

git status --porcelain 退出 0。全仓入场已有其它回合的变动与未跟踪产物，未清理或接管；本轮变动只有 PRD/ARCH 正文与注册产物、契约债 pin、计划草案与派生投影、两份跟版助手与历史草案、impact@2 与证据、三份占位、工具追加账本（含 HEAD）及本报告。旧注册快照与旧占位保留。未写 drawings/**、dispatch/DRW-0048/**、src/**、tests/** 或 reqdiscuss/**；未暂存、提交、改 Git 索引或跑 codex exec。
