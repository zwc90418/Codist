ARCH-0001 rev20：`codist/arch@3` → `@4` 的契约升级 + AC-101/102/103/104 分句的机器门接线。

**为什么做**：A② 迁移 DRW-0008 时的隔离审计（`dispatch/A2-DRW-0008/audit.md`，独立复评
`audit-review-r1.md`）证明这几条 AC 有多条分句没有机器门——`arch check` 不调用 `arch_drivers`；
`arch@3` 没有目标/差距/迁移字段，所以「缺差距」「缺退役日期」机器判不了；模块映射没有
「当前源码文件集」的完整性判据；检查器读系统时钟没有静态门；V1–V12 允许清单不判增量；
缺逐组件边界反例。operator 裁决「连 ARCH schema 一起大修」。

**这一版做了什么**：`@4` 在 `@3` 之上新增必填 `mode`/`minimal_waiver`、`modules[].status`、
`components[].rejects`、`current_state[].evidence[].kind`（按路径绑定 code/migration/dependency/artifact）、
`target_state`/`gaps`/`migrations`（`retire_at` 可解析、切片步号连续且期限单调）、`drivers[].calibrated`；
把驱动完整性、文件集双向映射、规模棘轮（基线取改动前 HEAD + 本轮增长逐项审批）、静态时钟闭包
（71 模块，含包初始化；一条例外只放行一次命中）、组件边界反例接进 `check_block`；
`arch check --json` 分栏输出 findings/warnings；`register` 文本分支照实打印 warnings。
`ARCH-0001` rev20 只补新字段与如实上提 rev19 正文的 V1–V12、G-2/G-3、S1–S6 切片与三条越层边，
组件/层/模块/ADR 语义不变（16 组件、107 模块：99 existing + 8 planned）。

**评审过程**：六轮独立 astra 评审（`dispatch/C4/review-r1…r6.md`，全部只读）。
r1 判 P1=8/P2=2；r2 复核 4 关 4 未关 + 1 新 P1；r3 复核 5 关 + 2 新 P1（都在时钟门）；
r4 复核后再修两条（未消费登记、局部别名外溢）；r5 复核 1 条（后置导入遮蔽先前调用）；
r6 针对顺序化解析与歧义 fail-closed 做终审。每一轮的 P0/P1 都按「成对负例 + 双入口同码 + 零事件零快照」
修完并各自留证，证据在 `dispatch/C4/run/02…11-*.out`。

**时钟门的判据边界**（`E_ARCH_CLOCK_READ`，写入收据与评审记录）：扫描 `src/codist/**/*.py` 的
**全部**文件（现 100 个），**不做任何 import/别名/作用域解析**；命中判据是调用形态
`.today()` / `.now()` / `.time(` / 裸 `time(`；每 `(path,line)` 的允许清单登记数必须等于命中数，
未消费登记、过期、清单外命中一律阻塞。当前命中 12 处 = 登记 12 条，逐位置相等。
（前八轮的实现曾在「静态 import 闭包」上被评审连续击穿——`from . import` 缺件、`from .pkg import *`
配 `__all__`、晚绑定别名——所以最终放弃闭包，改为全包扫描：没有导入图就没有导入边漏洞。）
动态导入/动态取值（`getattr`/`eval`/`exec`/`importlib`）、裸重命名调用（`from time import time as t; t()`）、
大小写变体（`.Today()`）是明确披露的合同外边界，不得把本门当作对所有运行路径的证明。

**明确仍挂账的分句（不是本轮实现）**：G-2 通用 ADR 接线（S2/A5）、G-3 `CheckContext` 注入
（S3/M3，V5 的 M2 到期已逾期）、三条越层边与两处 domain 读盘（M3）、`ownership.py` 存量规模债
（机器基线 1207，M8 降到 400；本版不算获批增长）、D8 预算未校准（只告警）。
这些都在 `gaps[]` 里带 owner 与 `retire_at`，没有一条被写成已绿。

**两个设计口径**：事件封套仍是 `codist/arch@3`（它表示「带 snapshot/confirmation 的现代事件」），
快照正文内容 schema 是 `codist/arch@4`，两者分别版本化；`content_digest` 仍排除 `confirmation`，
所以签字前后 `arch_hash` 不变（`52c2ad29…`）。
