# C4-r11 收据：ARCH @4

真实候选 `arch check` 退出 0，0 阻塞、20 告警；`--placeholder` 退出 2，唯一阻塞 `E_PLACEHOLDER_MISSING`。两个调用各跑两次，字节一致。既有 49 个坏输入的 ARCH 检查／注册入口仍同码同告警、零事件、零快照；推进门三个坏输入在两个入口同码且不落事件或产物。32 个定向模块共 321 项全部通过，详见 `report-r11.md`。

| 评审项 | 判据 → 代码位置 | 实测证据 |
|---|---|---|
| P1-1 推进门 | 已注册 pin 的 `@4` 正文复用 `src/codist/arch_contract.py:44`。里程碑核事件快照，图纸核已注册 hash；两者用同一个模式判据并报 `/arch`。`src/codist/milestones.py:404`、`src/codist/arch_snapshot.py:88`、`src/codist/drawing_arch_pin.py:411`。 | `run/02-gate-probes.out:54`、`run/07-pair-through-entry.out:51`：4 组件、缺理由、缺 mode 各只报指定码、退出 2；有效 minimal 和真实 rev20 standard 都退出 0。 |
| r4 P1 时钟例外：双向计数 | `src/codist/arch_clock.py:123`：逐 `(path, line)` 匹配，额外调用报源码行，未消费登记按清单原下标逐条阻断。11 条既有例外不变，rev21 均过期。 | `run/05-clock-scan.out:26`：一对一和二对二退 0；二对一报源码行；一对二报 `/clock-allowlist/1`，零对二报 `/clock-allowlist/0` 和 `/clock-allowlist/1`，均退 2。 |
| r6 P1 时钟门：按调用形态判（fail-closed）+ 闭包按静态 import | `src/codist/arch_clock.py:23`：任意接收者的 `.today()`、`.now()`、`.time()` 及裸 `time()` 按形态拒绝；不解析绑定。静态 import 闭包与逐条例外不变。 | `run/05-clock-scan.out:40`：模块晚绑定、闭包晚导入、赋值别名均退出 2 并定位调用行；裸 `t()` 不在合同内，退出 0。真仓仍 71 个模块，11 次命中与 11 条登记逐位置相等。 |
| r7 P1 时钟门：静态导入缺文件 fail-closed（含 `from . import`） | `src/codist/arch_clock.py:64`：无条件将命名子模块入队；缺失时定位导入语句并报 `E_ARCH_CLOCK_READ`。显式 `from .leaf import check` 缺件仍定位模块文件。 | `run/05-clock-scan.out:46`：有时钟调用退 2、缺件退 2；显式导入有文件退 0、删掉退 2。 |
| r14 P1 时钟门（当前，取代上面的静态 import 闭包）：链接 fail-closed + 按声明解码 | `src/codist/arch_clock.py:36`：全树扫描，源码根或子目录为符号链接／junction 时按目录路径报 `E_ARCH_CLOCK_READ`，不进入链接目标。`src/codist/arch_clock.py:67`：把源码字节交给 Python 按编码声明解析，解码失败仍阻断。 | `run/05-clock-scan.out:1`：100 文件，12 次命中与 12 条登记逐位置相等；`run/05-clock-scan.out:24`：真实 junction 退 2，真实符号链接因 `WinError 1314` 跳过，普通目录及两种编码均指向调用行。根与子目录的两类链接检查均有 mock 回归，见 `report-r14.md`。 |
| P1-7 三条越层边 | `G-LAYER-EDGE-1/2/3` 各保留归属层、收敛方案与 `supervisor/M3`，不改 `code_registry` 的 `cli` 归属。`arch/ARCH-0001.md:2442`。 | `run/02-gate-probes.out:59`：AST 实查三条 import。EDGE-3 同一条 import 从第 42 行移到第 18 行；候选按授权原样保留旧行号。 |
| 新 P1 权威码表 | `OTHER_CODES` 登记 `@4` 新码，源码字面量必须进入 `KNOWN_REJECT_CODES`，实际推进拒绝码直接喂给 wiring 校验。`src/codist/drawing_codes.py:670`、`tests/test_arch_progression.py:137`、`tests/test_arch_progression.py:158`。 | `run/11-code-registry.out:1`：35 个检查码全为 `True`；`run/04-target-tests.out:4`：三个真实码可作为 wiring 负例，未知码仍拒。 |
| 新 P2 文本告警 | 注册文本成功、失败都打印独立的 `warnings`，JSON 分支不变。`src/codist/arch.py:88`、`tests/test_arch_cli_json.py:87`。 | `run/04-target-tests.out:4`：临时根成功 0、失败 2，都断言 stdout 含 `W_ARCH_BUDGET_UNCALIBRATED`。 |
| P1-6 规模旧债 | 所有 `lines` 等于变更前 HEAD。仅 5 个确有增长的文件有足额审批；`ownership.py` 基线 1207、无审批、due 20。rev19 的 898/M2 逾期单独入 `G-DEBT-OWNERSHIP-SIZE`。`arch/ratchet.json:167`、`arch/ARCH-0001.md:2463`、`src/codist/arch_review.py:297`。 | `run/10-ratchet-baseline.out:1`：46 项逐个对 HEAD；`run/10-ratchet-baseline.out:30` 为 `1207/1207/1207/none`，rev21 只报该项逾期、不报该项获批。 |

## 范围与待办对照

| 本轮处理 | 明确不做或顺延 |
|---|---|
| 修复 r7 静态导入缺文件 P1；复跑既有门禁探针及 32 个定向模块。 | 静态 import 决定扫描范围；裸 `t()` 等不匹配形态的调用不猜测绑定。不改 ARCH 候选或时钟允许清单，不注册、不签字、不重建。 |
| 补静态时钟闭包并登记回退 | G-3/S3/M3 仍要迁入 `CheckContext`；V5 原 M2 逾期未消除。G-2/S2/A5 的通用 ADR 接线保持原期。 |
| 逐条登记三条越层边和规模旧债 | M3：三条边收敛、两处 domain 读盘拆边界、静态层比对门；M8：`ownership.py` 降到 400；机器 due 仍为 20，不把 M8 当成放行。 |
| 不改变现有预算或组件需求归属 | D8 待实测校准；14 条未承载 REQ 逐条已有 `supervisor/M7` 记录。 |

验证中的制品写入仅在临时根执行；真仓未签字、注册或重建。从仓库根设置 `PYTHONPATH=src;.`，用 Python 3.12+ 执行 `-B -X utf8 dispatch/C4/run/probe_r11.py` 复跑。
