# DONE — A8（M5 前最后一轮：全链覆盖收据）

```yaml
status: done
round: A8
head: 12d18e1
base_head: 08de323
branch: main
ledger_events: 175
ledger_events_added: 0
committed: false
codex_final: P0=0 / P1=0 / P2=1 ACCEPT
```

## 一句话

主链五阶段（需求讨论 → PRD → ARCH → 里程碑 → 图纸）的**能力覆盖**已做成可复跑的
机器收据：**25/25 门禁 exit 0**，REQ 101 中 **85 已被已注册图纸认领**、16 条属
M5/M6 计划；收口对账到账本 **seq175**；本轮 0 账本事件、0 提交、已注册产物 0 diff。

## 交付物（全部在 `dispatch/M4/A8/`）

| 文件 | 说明 |
|---|---|
| `coverage_check.py` | 只读检查器：25 条门禁 + 覆盖计数 + 收口对账 + 只读自证；默认 exit 0 |
| `coverage.json` | 结构化结果（`generated_at` 外可逐字节复现） |
| `COVERAGE-RECEIPT.md` | 结论、五阶段表、覆盖数字、不覆盖清单、复跑、未验 |
| `logs/` | `coverage.txt`、25 份门禁原始输出、跑前/跑后快照、`determinism.txt`、`full-tests.txt`、`closure-optional-check.txt` |
| `codex-task.md` | 自包含评审任务 |
| `codex.md` / `codex-round1.md` / `codex-round2.md` / `codex-round3.md` | 三轮评审结论 |
| `report.md` | 督导复跑清单 |
| `DONE.md` | 本文件 |

## 验收实测

| 验收 | 结果 |
|---|---|
| `py -3 dispatch/M4/A8/coverage_check.py` | **exit 0**（默认写 `coverage.json` + `logs/`） |
| 25 条门禁 | **25/25 exit 0**（13 张图逐张 `--stage list` + `registry rebuild --check`） |
| REQ 覆盖 | **101 = 85 covered + 16 uncovered**（M5 11 / M6 5） |
| AC 覆盖 | **125 = 101 covered + 24 uncovered**（M5 16 / M6 8） |
| 图纸完整性 | 13 张图的 md revision / `drawing_hash` 与注册值全部一致；registry 95 条 0 diff |
| 收口 | `docs/closure/M4.json` `ledger_seq=175`；`evidence_digest=837da70d…`、`content_digest=68644a96…`；59 条 evidence 重算一致 |
| 评审计数 | placeholder **4**、`REVIEW-DEBT.json` **16 条未清**（不是已评审） |
| 只读 | 受保护路径 180 文件 + 账本 **175 → 175**，A8 外 `git status` 一致 |
| 可重复 | 两次默认运行 `coverage.json` 除 `generated_at` 外**逐字节相同** |
| 全量测试 | **2147 tests OK**（162.6s，`logs/full-tests.txt`） |

## codex 评审（只读，`gpt-6-astra` / high）

| 轮次 | 结论 | 处理 |
|---|---|---|
| round 1 | `P0=2 / P1=0 / P2=0 REJECT` | P0-1 输出路径可越界 → 全部输出限制到 A8 并拒绝链接；P0-2 `plan --check` 的 `.lock` 写路径 → 保留原始失败 + 同一 `derive/render` 无锁等价回退 |
| round 2 | `P0=1 / P1=0 / P2=0 REJECT` | 日志子文件链接逃逸 → 写入前枚举全部输出文件（路径 + 硬链接）+ `os.replace` 原子写 + `after_write` 快照 |
| round 3 | **`P0=0 / P1=0 / P2=1 ACCEPT`** | P2 为非阻塞：第三份快照早于最后两个 JSON/`coverage.txt`；已有路径校验与原子替换，未改代码以保持“评审过的字节 = 交付的字节” |

## 已知发现 / 风险

1. **closure 证据漂移（一次性 `--with-closure` 验证）**：`closure check --milestone M4`
   本身 exit 0 / gaps 0，但新算 `evidence_digest=b5e51ec8…`、`content_digest=d34f5447…`
   与 seq175 的 `837da70d…` / `68644a96…` 不一致（最可能是 A7 在 M4 收口后新增 43 条测试）。
   按“事件是历史事实、不改写”的规则未动 seq175；重收口需写 seq176，超出 A8 只读边界，
   留给督导/M5 决定。默认收据不依赖这次重跑（`docs/closure/M4.json` 与 seq175 事件一致）。
2. **P2（非阻塞）**：`read_only.after_write` 早于最后两个结果 JSON 与 `coverage.txt`；
   输出路径校验 + 原子替换已封住越界，codex 未发现实际改动。
3. `plan --check` 在只读工作区无法以 `O_RDWR` 打开 `ledger/.lock`；脚本保留原始失败，
   用同一 `derive/render` 无锁等价检查回退（记 `degraded`）。本轮交付运行未触发。
4. `prd check` 有 11 条 `E_AC_UNREACHABLE` **warn**（指向 M5/M6 未实现模块），exit 0；
   图纸自检有 3 条存量 `RUN-DEBT` advisory（DRW-0005 ×2、DRW-0007 ×1，target M5）。

## 边界确认

- 未改 `prd/**`、`drawings/**`、`arch/**`、`docs/plan.milestones.json`、`reviews/**`、`docs/closure/**`；
- 未写真实账本：**175** 条，末条 seq175；
- 未提交 Git：HEAD 仍为 `12d18e1`；工作树只有 `dispatch/M4/A8/**` 未跟踪文件。

## 下一步（M5）

1. 决定是否用 `closure confirm --milestone M4` 重收口（会写 seq176）；若重收口，先确认
   A7 新增测试造成的证据漂移可接受。
2. M5：评审机器（`review.jsonl`、17 码、p0–p3、accepted）、清 `REVIEW-DEBT` 16 条、
   PRD rev19 / ARCH rev4 / DRW-0014 的占位评审。
3. M6：6 条作者体验项。
