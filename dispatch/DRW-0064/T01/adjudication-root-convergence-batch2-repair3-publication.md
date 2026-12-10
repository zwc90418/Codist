# DRW-0064/T01 Batch 2 第三次修复包一裁决：持久化发布终点与崩溃恢复

> 时间：2026-12-10T14:26:45+08:00  
> 状态：Repair 2 未收敛；操作员已选择方案 B。本裁决只授权“发布记录与恢复协议”修复包，不是 T01 受理。  
> 授权：`operator@2026-12-10T14:26:45+08:00:t01-batch2-publication-record-b#DRW-0064/T01`  
> 写集自主权：`operator@2026-12-10T07:34:03+08:00:t01-file-and-writeset-autonomy#DRW-0064/T01`

## 结论

源码取证调查确认 S-07 的根因是共享发布器把“已发布 seq 下界”抬成全局时间授权，导致后来追加的历史倒序事件进入投影。仅加 seq 上限可封住 S-07，但无法在 plan 内容重复、registry 末行丢失或投影损坏时可靠恢复已发布终点。

操作员已选择 B：持久化可恢复的发布终点。Batch 2 后续拆成两个串行包：

1. **本包 R-25**：发布记录协议、四类发布器、显式 rebuild 写边与崩溃矩阵。
2. **后续包 R-26**：R-13 legacy/债表单次取证、R-16 多绑定、R-17 激活有效时间、R-18/R-20 历史快照消费、R-23 提交边证据。

本包完成后必须独立验收，再派后续包；不得合并成一次大修，不得借此迁移 Batch 3 的其它 amend 生命周期。

## R-25（P1）持久化发布终点与统一发布边界

### 已确认问题

- `refresh_visible_events` 用已发布事件最大 seq 造 floor_prefix，再把 floor_prefix 最大有效时间作为全账本 cutoff；S-07 中旧 rev1 调用把 M2 推进到 M3。
- plan 仅按内容摘要反查发布事件，A→B→A 会误认旧终点；PRD/drawing/ARCH 的 registry 匹配在末行丢失后也无法恢复终点。
- ARCH 显式 rebuild 在 sidecar 锁前计算字节，drawing 显式 rebuild 走账本锁与独立替换，可绕过 Phase C 顺序。
- 当前 sidecar 宿主锁路径依赖进程临时目录，不同 TEMP 下不是同一锁域。

### 必修语义

在投影锁内定义：

- `L`：重读并验链的物理事件序列。
- `W`：本次成功首写或可见重放交出的可见前缀终点 `(seq, hash)`，必须来自本次事务视图，不得用目标版本号代替。
- `P`：发布记录可证实的旧发布终点 `(seq, hash)`。
- `C`：本次原有时间截止点。

计算：

```text
Q = min(W.seq, last_seq(visible_prefix(L, C)))
N = max(P.seq, Q)
发布 L 中截至 N 的连续前缀
```

`P` 只保留已经发布的部分，`W` 与 `C` 共同约束本次新增部分。禁止把 `P` 的有效时间加入 `C`。隐藏/延期结果在发布前结束；事件可见后的合法重放零追加补发布。

### 发布记录

允许新增以下持久制品：

- `docs/.plan-publication.json`
- `prd/.registration-publication.json`
- `arch/.registration-publication.json`
- `drawings/.projection-publication.json`

记录 schema 至少绑定：

- `schema = codist/projection-publication@1` 与 `kind`。
- 旧/新发布终点 `(seq, hash)`。
- 本次目标文件相对路径与 SHA-256 清单。
- `prepared` / `committed` 状态。
- 足够的输入身份以拒绝错链、错对象或伪造 caller 数据。

写入顺序：

1. 投影锁内验链、校验输入与目标字节。
2. 原子写 `prepared` 记录。
3. 原子替换各目标文件；同字节不重写。
4. 原子写 `committed` 记录。
5. 崩溃恢复按 `prepared` 记录幂等补写目标并完成提交；不可变快照损坏仍 fail-closed。

首次迁移无记录时，只有现有投影能唯一对应已验证事件终点时才引导 `P`；A→B→A、末行丢失或投影损坏等歧义场景必须保留可疑文件并返回可重试恢复错误，或由覆盖旧终点的全新可见视图重建。投影与记录同时丢失且时钟回拨时 fail-closed，禁止猜造历史字节。

### 锁域

- 同一投影目录的 Phase C、显式 rebuild 与恢复必须使用同一跨进程锁。
- 锁身份不得依赖进程 TEMP；使用稳定用户缓存目录或等价跨平台方案。
- 锁文件不得残留为未批准仓内持久路径。

### ARCH 映射

允许新增 `src/codist/projection_publication.py`，归属 `drawing / io / planned`，上限 400 行。为避免改动当前活动图纸的 ARCH pin，本包采用精确临时映射例外，不注册新 ARCH 版本；例外只豁免新模块未映射与精确未归层导入事实，不放行真实越层、时钟、棘轮、行为、安全、并发或隐藏事实门。到期 before M10C closure。

## 生产与测试写集

允许修改：

- 新增 `src/codist/projection_publication.py`。
- `drawing_archive.py`、`plan_inputs.py`、`prd_registry.py`、`arch_snapshot.py`、`arch_register.py`、`drawing.py`、`drawing_registry.py`。
- 新增 `tests/test_projection_publication.py`。
- 更新 `tests/test_registration_write_tx.py`。

禁止：新增事件类型、改 PRD/ARCH/图纸/通道配置、改写历史账本或不可变快照、删改既有断言、加 skip/expectedFailure、把 `arch check` 红写绿、写 Git、请求 HostReview、推进 T02。

## 必须证据

1. R-25 先红后绿；S-07 四类发布器全部封闭。
2. 首写、可见重放、重复发布、同 cutoff 多事件、严格未来后缀、隐藏/延期、冲突零投影。
3. 两写者颠倒 Phase C 顺序；显式 rebuild 与 Phase C 交错。
4. PLAN A→B→A、四类 registry 末行丢失、投影损坏、记录损坏、错链/错对象。
5. `prepared` 记录与每个目标文件替换断点的崩溃恢复；drawing 归档、REGISTRY、OWNERS 分别可重试。
6. 首次迁移引导正例与歧义 fail-closed 反例；真实仓库引导记录必须来自已验证当前账本与投影。
7. 既有 20 套件、Batch 1、C-02–C-08、架构例外、棘轮、规则、diff check、账本校验与 1,109 保护对象审计。
8. 不跑全量 `unittest discover`，不启动 nested review；完成后回 idle / `propose_pending`，交督导复核与独立复审。
