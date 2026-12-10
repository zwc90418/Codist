# DRW-0064/T01 Batch 2 第三次修复包一修正裁决：R-27–R-32

> 时间：2026-12-10T15:55:00+08:00  
> 状态：包一独立复审 `fail`，P0=0 / P1=6 / P2=0。六项均为行为或架构缺陷，不作豁免。  
> 授权：`operator@2026-12-10T14:26:45+08:00:t01-batch2-publication-record-b#DRW-0064/T01`  
> 文件/写集自主权：`operator@2026-12-10T07:34:03+08:00:t01-file-and-writeset-autonomy#DRW-0064/T01`

## 结论与收敛纪律

接受独立复审 P1-1–P1-6，编号 R-27–R-32。根因都集中在新发布协议的“共享端点边界、记录恢复、锁域与依赖方向”，不是证据格式问题。

本轮只做包一修正，不处理 R-26。若本轮独立复审仍有 P0/P1，或督导复验确认任一 R-27–R-32 未封闭，则立即停止原样补丁，转 §2.3 只读调查；不得直接开第三轮修补。

## R-27（P1）drawing 共享端点不得越权推进 OWNERS

- 事实：无发布记录时，显式 `drawing registry rebuild` 可把共享端点推进到 rev2，但目标清单只有 `drawings/REGISTRY.json`；随后携带 `W=rev1` 的旧 Phase C 会借 `P=rev2` 首次写出 rev2 属主数据。
- 必修：共享端点只能覆盖该类已经完整发布的目标集合。显式 rebuild 在推进端点前必须同时构建应发布的 `OWNERS.json`；若无法构建但可见事件含属主声明或既有非空 OWNERS，必须 fail-closed，不得只推进 REGISTRY。
- 回归：无记录首次 rebuild rev2 → 回拨旧 Phase C rev1，OWNERS 不得被旧调用首次发布；正常完整 rebuild 后旧调用不得回归。

## R-28（P1）prepared/committed 清单必须先按旧端点校验

- 事实：prepared 记录在端点推进时跳过旧目标摘要比较；ARCH committed 在同端点也跳过比较，均可静默覆盖被篡改记录。
- 必修：
  1. 已有 `prepared` 且请求新端点时，必须先证明旧目标已全部按旧清单落盘并完成旧 `committed`，否则拒绝推进并保留记录，要求先按原端点恢复。
  2. 同端点重算目标必须与 prepared/committed 清单比较；ARCH 不得例外。
  3. 继续区分“记录被篡改”与“投影损坏”：重算字节与记录一致时允许修复损坏投影；重算字节与记录不一致时拒绝并保留记录。
- 回归：prepared 清单篡改 + 新端点、ARCH committed 清单篡改 + 同端点均 fail-closed；正常 prepared 逐断点恢复仍成功。

## R-29（P1）ARCH 两个生产写入口共用同一目标构建器

- 事实：显式 rebuild 的 ratchet hook 会加入基线孤儿诊断，普通注册重放不会；同一 prepared 在入口切换后重算摘要不同，合法恢复被拒。
- 必修：`arch.register` 成功/可见重放与 `arch rebuild` 在投影锁内使用同一确定性目标构建逻辑，包括 ratchet/orphan 诊断；不得依赖入口身份产生不同字节。
- 回归：显式 rebuild prepared → 普通注册重放恢复成功；普通注册 prepared → 显式 rebuild 恢复成功；隐藏后缀仍不得进入 orphans。

## R-30（P1）跨进程锁根不得被单进程环境覆盖

- 事实：`LOCALAPPDATA` / `XDG_CACHE_HOME` 可让同一工作区得到不同锁文件。
- 必修：锁根使用操作系统确认的稳定用户目录或等价方案，不读取可被单进程覆盖的 `LOCALAPPDATA`、`XDG_CACHE_HOME`、`TEMP/TMP/TMPDIR`。仓内仍不得残留 `.lock`。
- 回归：双进程使用不同 TEMP **且不同 LOCALAPPDATA/XDG_CACHE_HOME** 仍互相排斥；锁路径相同。

## R-31（P1）投影与记录双失时旧调用不得部分回退

- 事实：两版 PLAN 同有效时刻 T，rev2 已发布后投影与记录双失；回拨墙钟下旧 `W=rev1` 仍看到 `C` 含 rev1/rev2，当前缺失分支只检查 C 之后，导致 P=0 并发布 rev1。
- 必修：无记录且主投影缺失时，只有 `Q` 覆盖全部相关物理事件才可初始化 P=0；否则 fail-closed。唯一引导或歧义分支继续保持原语义。
- 回归：同 cutoff 双失 + 旧 W 必须拒绝且不写投影/记录；覆盖全部相关事件的新 W 可重建。

## R-32（P1）消除共享发布模块的生产依赖环

- 事实：`projection_publication → ledger_store → ratchet_inputs → arch_snapshot → projection_publication`。
- 必修：共享发布模块不得反向导入 `ledger_store`。由调用方在投影锁内注入“重读并验证物理账本”的只读回调；四类发布器均须注入，回调之外不得形成等价运行时环。
- 回归：AST/运行时导入扫描无生产依赖环；验链仍在投影锁内执行，伪造 caller 与错链拒却不回归。

## 写集与行数

允许：

- 新增 `src/codist/projection_lock.py`（≤200 行），仅承载稳定锁域；临时映射 `drawing / io / planned`，到 M10C closure 前转正。
- 修改 `projection_publication.py`（≤400）、`drawing_archive.py`（≤400）、`plan_inputs.py`（≤400）、`prd_registry.py`（≤400）、`arch_snapshot.py`（≤400）、`arch_register.py`（≤489）、`drawing.py`（≤1676）、`drawing_registry.py`（≤524）。
- 更新 `tests/test_projection_publication.py`、`tests/test_registration_write_tx.py`；所有新回归优先放入发布协议测试，避免无谓扩面。
- 追加 `dispatch/DRW-0064/T01/receipt.md`。

禁止：改 PRD/ARCH/图纸/通道配置/事件类型/历史账本与不可变快照；删改既有断言；加 skip/expectedFailure；写 Git；HostReview；canonical 报告/评审请求；R-26；T02。

## 必须证据

1. R-27–R-32 先红后绿；每项给反例、修复后同反例转绿。
2. 重跑包一完整矩阵：四类 S-07、双写者、显式 rebuild 交错、A→B→A、末行丢失、投影/记录损坏、错链/错对象、全目标断点、双失回拨、隐藏/延期/冲突零记录。
3. 20 套件、Batch 1、C-02–C-08、架构精确例外、棘轮、规则、diff check、账本全量校验、1,161 保护对象与生产依赖环扫描。
4. 不跑全量 discover，不启动 nested review；完成后 idle / `propose_pending`，交督导复核与独立复审。

## 操作员追加止损（2026-12-10T16:17:25+08:00）

若本轮修正后仍有 P0/P1，或督导复验确认任一 R-27–R-32 未封闭，则不再派下一轮修复。督导保存当前代码、测试、收据和复审证据后，按本任务精确文件范围提交并 push 到 `2machine-transfer`，更新 PR #6，写明未修复 findings、验证结果和停止原因，然后停止本班推进；不合并 PR，不继续 R-26/Batch 3–6/T02，不重启 supervisor。授权原文见 `dispatch/M10/operator-authorizations.md`。
