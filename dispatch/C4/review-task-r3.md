# 复评 r3：C4-r5 是否关闭 r2 的 4 条未关 + 2 条新发现

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。
r2（`dispatch/C4/review-r2.md`）判 `P0=0 / P1=5 / P2=1`、不能注册；worker 已按 r2 的「最小修复面」
逐条修（C4-r5）。你判**每条是否真关**、**有没有新问题**。结论直接决定能否签字注册。

## 本轮候选（自己复算，别信转述）

- `arch/ARCH-0001.md`：`@4` rev20 未签字候选；**105746 字节**，sha256 `c876cae7…`，
  `arch_hash`（去 confirmation）`52c2ad29…`；16 组件 / 107 模块（99 existing、8 planned）；
  `mode: standard`；`gaps` 20 条（含 `G-LAYER-EDGE-1/2/3`、`G-DEBT-OWNERSHIP-SIZE`）；
  `migrations` 6 条（S1–S6）。
- 代码新增：`arch_schema.progression_mode_findings`、`arch_snapshot.pinned_mode_findings`，
  接到 `milestones` 与 `drawing_arch_pin`；`arch_clock` 的 ImportFrom 闭包；`OTHER_CODES` 新码；
  `arch.py` 文本分支打印 warnings。
- 配置：`arch/ratchet.json`（46 条，全部 `lines` = HEAD 实测；5 条当轮增长 approval；
  `ownership.py` 1207 无审批）、`arch/clock-allowlist.json`（11 条，含 `reason`）。
- 证据：`dispatch/C4/run/02…11-*.out`、`receipt.md`、`report-r5.md`。

## 必须逐条判定

| 编号 | r2 的问题 | 核什么 |
|---|---|---|
| P1-1 | minimal 只在字段门，推进门没判 | `milestones confirm` 与 `drawing check` 是否真的对「4 组件 / 缺 reason / 缺 mode」各退 2 并报 `/arch`；`standard`（真实 rev20）与合法 minimal 是否退 0；有没有第二套判定（只许复用 `arch_contract` 那一份） |
| P1-4 | 时钟闭包漏 `drawing_task`；缺文件静默 | 闭包是否含 `drawing_task`（70 模块）；两处 `date.today()` 是否在允许清单且 `reason` 非空；清单外新增/过期/缺文件是否都拒；**ctx 仍记 G-3 是否如实** |
| P1-6 | `ownership.py` 旧债被记成本轮获批 | `ratchet.json` 全部 `lines` 是否 = HEAD 实测（`ownership.py` 1207、`arch_register` 470、`arch_schema` 482）；approval 是否只给本轮真增长（5 个文件）；`ownership` 是否无 approval 且 rev21 报 `E_ARCH_RATCHET_OVERDUE` |
| P1-7 | 三条越层边没登记 | `G-LAYER-EDGE-1/2/3` 是否逐条点名真实 import 行号与层；是否只写「将来扫描」的泛泛话 |
| 新 P1 | 三条 minimal 码不在权威码表 | `is_known_reject_code` 对 `E_ARCH_MODE`/`E_ARCH_MINIMAL_LIMIT`/`E_ARCH_MINIMAL_WAIVER` 是否 True；`@4` 新增的**全部** `E_ARCH_*`/`W_ARCH_*` 是否都进 `KNOWN_REJECT_CODES`；有没有漏的（自己从源码字面量扫一遍比对） |
| 新 P2 | 注册文本 CLI 丢 warnings | 成功与失败两条文本路径是否都打印 `warnings`；JSON 是否不变 |

## 三个额外判断

1. **`E_ARCH_MINIMAL_LIMIT` 等码进入 `KNOWN_REJECT_CODES` 会不会让图纸负例「靠闭集放行」**：
   即某张图把 `E_ARCH_MINIMAL_LIMIT` 写成 wiring 负例，是否真能由某个真实命令触发？若不能，
   这条闭集登记是否只是让码「看起来合法」？给出你的判断与依据。
2. **推进门读的是「已注册 pin 的正文」还是「账本事件快照」**：两条路径（`arch_snapshot.pinned_mode_findings`
   与 `drawing_arch_pin`）在「已注册 rev19（`@3`，无 mode 字段）」时会不会误判红？历史图纸不应因
   新版 schema 被追溯判红——核这一点。
3. **`arch check` 现在 20 条 warning（14 REQ 未承载 + 1 预算 + 5 增长获批）是否可接受**：
   r2 已接受「14 条可以带着走」；本轮新增的 5 条获批增长是否都对应真实增量（逐个核 `HEAD vs 实测`）。

## 硬规矩

- **只读**：不许写文件、不许改 `src/`/`tests/`/`arch/`；可跑只读命令与单模块测试，**不许跑全量套件**、
  不许 `arch register`/`arch rebuild`、不许起 codex、不许 Git 写。
- 每条结论带 `file:line` 或证据路径；空结论按「未核」计 P1。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字注册：能/不能 + 一句话>

## 逐条复核
| 编号 | 关掉了？ | 证据 | 残留 |

## 三个额外判断
<结论 + 理由>

## 新发现
<或「无」>

## 最小修复面
<若不能注册，逐条一句话>
```
