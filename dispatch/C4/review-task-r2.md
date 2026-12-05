# 复评 r2：C4-r4 是否关闭了 r1 的 8 条 P1

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。
上一轮你判 `P0=0 / P1=8 / P2=2`、不得签字注册（`dispatch/C4/review-r1.md`）。本轮 worker 已逐条修，
你要判定**每条是否真的关掉**，以及**有没有引入新问题**。结论直接决定 ARCH-0001 rev20 能否签字注册。

## 本轮候选

- `arch/ARCH-0001.md`：`@4` rev20 草稿（未签字），104289 字节，sha256 `2bbce66c…`，
  `arch_hash`（去 confirmation 的 canonical）`546f9ec6…`；16 组件 / 107 模块（99 existing、8 planned）；
  `mode: standard`；`gaps` 17 条（V1–V12 + G-2 + G-3 + 3 条新 IO/层 gap）；`migrations` 6 条（S1–S6）。
- 代码：`src/codist/arch_{contract,clock,ratchet,model,evidence,drivers,register,schema,layers,review}.py`、`arch.py`
- 配置：`arch/ratchet.json`（46 条，含 `approval`）、`arch/clock-allowlist.json`（9 条，含 `reason`）
- 证据：`dispatch/C4/run/02…10-*.out`、`dispatch/C4/receipt.md`、`report-r4.md`

## 必须逐条判定（r1 的 P1）

| 编号 | r1 的问题 | 你要核什么 |
|---|---|---|
| P1-1 | minimal 模式在推进门没判 | `@4` 的 `mode`/`minimal_waiver` 门是否真拒（4 组件 / 缺 reason / deployments=2 / concurrency=true），且 `standard` 不被误判 |
| P1-2 | 证据门误放（`dispatch/` 标 code、`DOCS/` 变体）又误拒（`docs/plan.milestones.json` 作 artifact） | 路径 casefold + kind 前缀绑定是否落进代码；`current_state=[]` 是否被拒；三类负例与那一类正例的实测 |
| P1-3 | 空驱动集放行 | `drivers=[]` 是否被拒（`E_ARCH_DRIVER`），且两入口同码、零事件零快照 |
| P1-4 | 时钟扫描范围不全、缺文件静默跳过 | 传递闭包是否覆盖 `drawing_task`/`prd`；缺文件是否报错；9 条允许清单是否都有 `reason`；**并判定**「ctx 注入仍挂 gap」是否算如实（不是偷换） |
| P1-5 | 缺源码根时全 planned 块放行 | `E_ARCH_MODULE_UNREADABLE`：缺目录 / 空目录 / 不可读三态是否都拒 |
| P1-6 | 棘轮基线从候选重算 | `arch/ratchet.json` 的 `lines` 是否等于 `HEAD` 实测（`arch_register` 470、`arch_schema` 482），增长是否走 `approval` 且记 `W_ARCH_RATCHET_APPROVED`；`due` 语义是否与 receipt 一致 |
| P1-7 | `code_registry` 层归属错；`arch_model`/`arch_ratchet` 新增读盘未登记 | `code_registry` 现在的 component/layer 有依据吗；两条 domain 读盘是否改成 gap（owner+due）或有别的交代 |
| P1-8 | G-2 期限被改、迁移切片取错章节 | 对照 `arch/ARCH-0001.rev19.md` §12：G-2=A5/S2、G-3=M3/S3 是否分开且原期限保留；`migrations` 是否是 §12.2 的 S1–S6 |
| P2-1 | `register_file` 漏 warnings | 返回里是否有 `warnings`，且不改 `ok` |
| P2-2 | 收据过期自相矛盾 | `receipt.md` 的「JSON 待授权」「09 退 1」是否已改对 |

## 三个额外的判断（要明确结论）

1. **`ownership.py` 的审批是否越权**：`arch/ratchet.json` 里 `ownership.py` 是 `lines: 898`（rev19 正文的历史上限）
   + `approval.lines: 1207` + `by: operator` + `capability_ref` 指向「C4 继续」那条授权。
   问：拿「继续大修 ARCH」这条授权去批准 898→1207 的**旧债**（不是本轮增长），
   是记录清楚还是越权？如果算越权，最小改法是什么（例如 `by: supervisor` + 一句话说明「旧债结转，非本轮增长」，
   或让它在 rev20 就报 OVERDUE）？
2. **`arch check` 仍有 19 条 warning（14 条 `W_ARCH_REQ_UNCOVERED` + 4 条 `W_ARCH_RATCHET_APPROVED` + 1 条预算）
   是否可接受**：这些 REQ 未被任何组件承载，是因为 ARCH rev19 起就没有逐条认领；rev20 没有新增也未消除。
   判：注册时是否必须先把 14 条 REQ 认领进 `components[].req_refs`，还是可以作为 warning 带着前进（给理由）。
3. **事件封套 `@3` / 内容 `@4`**：r1 判接受；本轮是否仍然成立（有没有被改坏）。

## 硬规矩

- **只读**：不许写文件、不许改 `src/`/`tests/`/`arch/`；可跑只读命令与单模块测试，**不许跑全量套件**、
  不许 `arch register`/`arch rebuild`、不许起 codex、不许 Git 写。
- 每条结论带 `file:line` 或证据路径；空结论按「未核」计 P1。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字注册：能/不能 + 一句话>

## r1 P1 逐条复核
| 编号 | 关掉了？ | 证据（file:line / run 文件） | 残留问题 |

## 三个额外判断
<逐条结论 + 理由>

## 新发现
<本轮新引入的问题，或「无」>

## 最小修复面
<若不能注册，逐条一句话>
```
