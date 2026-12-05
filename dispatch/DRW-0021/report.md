STATUS: blocked

# DRW-0021 rev1 回执（图纸 + `@2` 评审记录已定稿；只剩一处两图共享的上游门缺陷）

## 1. 六个任务

| 任务 | 标题 | 覆盖 |
|---|---|---|
| T01 | 通道配置与串行探针：按 `worker_type` 的组、优先级探针、全失败落 `dispatch.deferred`、实际组与提示词哈希入报告/收据、worker 不能选组 | REQ-145 / AC-170（c1–c4） |
| T02 | 提交合同与提交门：阶段序列与越级拒绝、四件套、`@2` 报告与内容哈希、P0/P1 归零 + P2 显式移交、review type 匹配、代码 reviewing 补齐 | REQ-142、REQ-143 / AC-167（c1–c7）、AC-168（c1–c11） |
| T03 | 图纸激活与幂等：`drawing.activated`（闭集+能力表在此任务）、`(id, revision)` 幂等、旧版不放行新版、未激活拒派、触发器可换 | REQ-150 / AC-175（c1–c5） |
| T04 | 干跑只读执行：三轴、只读 runner、豁免激活与 current、`dispatch/<图>/dry-run.md` 绑 hash 与 `at`、不写仓库不提交、review 记 `not_applicable` | REQ-144 / AC-169（c1–c5） |
| T05 | 里程碑教学门：教学增量 + 冷启动复跑证据（首次建基线、后续对比上轮）、缺项拒收口、教学债 owner+到期、M7 起生效 | REQ-152 / AC-177（c1–c4） |
| T06 | 集成回归：新模块进 doctor、两份 docs 对账、十条回归（`drawing.activated` 的闭集登记在 T03） | 交叉（回归锚 AC-170/AC-175） |

9 个模块（全在 ARCH rev19）／9 入口／16 wiring（负例全部绑已登记码）／36 case 全认领。

## 2. `drawing check` 退出码

| 阶段 | 命令 | 退出码 | 剩余 block finding |
|---|---|---|---|
| rev1 初稿 | `check --stage list` | 2 | 30+ 条 drawing 侧（dry-run、produces/consumes、接线端点、跨属主、fixture 归宿等） |
| 修完 drawing 侧 | `check`（full / list） | 2 | 11 条，全部上游（占位、影响面、PRD `@2` 首图门） |
| 补 `@2` 评审记录后 | `check` | 2 | 10 条：8 条 PRD `@2` 首图门 + 2 条影响面/grant 诊断 |
| 督导落影响面记录后（定稿） | `check` = `run/01-drawing-check.out` | **2** | **8 条**，全部是 PRD `@2` 首图门（两图共享） |
| 定稿 | `check --stage list` = `run/02-drawing-list.out` | **2** | 同上 |
| 定稿 | `codist.arch check arch/ARCH-0001.md` = `run/03-arch-check.out` | **0** | — |
| 定稿 | `codist.doctor --skills` = `run/04-doctor.out` | **0** | — |

`E_PLACEHOLDER_MISSING` 已由 `reviews/DRW-0021.rev1.review.json` 消掉；两条影响面 finding 也随督导的
`arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json`（level `none`）消失。剩下 8 条是
`prd_revision.review_gate` 读不了 `@2` 形状 PRD 记录（实测 DRW-0020 同 8 条）；没有改校验器、没有加豁免。
修法与下一步见 `blocked.md`。

## 3. 上游 pin（以运行时为准）

| 上游 | 版本 | hash（`review_store.registered_content_hash`） |
|---|---|---|
| PRD-0001 | rev33 | `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH-0001 | **rev19** | `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |

最终以督导 `msg-arch19.txt` 为准：ARCH rev19（seq245）是最新，`review_store.latest_revision` 复核为 19；
图与评审记录的 `input.pins` 都钉 rev33/rev19。中途按补充试过 rev18，`E_ARCH_STALE` 立即要求重钉，
已回退。

## 4. 与 DRW-0020 的跨图依赖

`codist/worker_config`（类型映射/通道配置）、`codist/worker_receipt@1`（收据：无收据不得提交、
`config` 与 `requested.config_digest` 一致）、`codist/worker_runtime`（三事件生命周期；
`started`/`deferred` 登记归 DRW-0020，本图只消费）。用
`package_installed(codist.worker_*)` 表达（`task_accepted` 只认本图任务、跨图 `depends_on`
要求目标已注册），理由与升级路径在图纸 §3/§7.4。共享 `tests/test_worker_contract.py` 由
DRW-0020 首建、本图 T01 `created` 登记路径并只追加七个类。

## 5. 自评审与 `@2` 记录

| 轮 | 文件 | 结论 |
|---|---|---|
| r1 | `dispatch/DRW-0021/codex-r1.md` | fail（P0=0 P1=4 P2=6 P3=1） |
| r2 | `dispatch/DRW-0021/codex-r2.md` | fail（P0=0 P1=2 P2=2 P3=1） |
| r3 | `dispatch/DRW-0021/codex-r3.md` | fail（P0=0 P1=0 P2=1 P3=2） |
| r4 | `dispatch/DRW-0021/codex-r4.md` | pass（P0=0 P1=0 P2=0 P3=1） |
| r5 | `dispatch/DRW-0021/codex-r5.md` | pass（P0–P3=0） |
| r6 | `dispatch/DRW-0021/codex-r6.md` | **pass（P0–P3=0，最终 pin/字节）** |

`reviews/DRW-0021.rev1.review.json`：照 `PRD-0001.rev33.review.json` 的形状，`mode/stage` 取
`review_model.axes` 实际值（`baseline` / `已出图未开工`），`input.pins` 与图一致，
`coverage` 含 7 anchors / 6 REQ / 6 AC / 6 tasks，`findings=[]`，`exits` 六条 codex 调用，
`conclusion=pass`，`at=2026-11-16T02:52:40+08:00`。
自检：`review_schema.validate_report(...)` → `[]`；`input.artifact.sha256` 与图纸当前字节一致
（`77225459…`，93852 字节），记录写在图纸定稿之后。

## 6. 边界

- 写权：`drawings/DRW-0021.md`、`dispatch/DRW-0021/**`、`reviews/DRW-0021.rev1.review.json`
  （第三项按补充 §2）。没碰 `prd/`、`arch/`、`ledger/`、`src/`、`tests/`、`docs/`；**没有 Git**。
- 没写实现、没注册、没改 `dispatch/DRW-0021/dry-run.md`（按补充 §3 留给督导的只读 runner）。
- 出图脚本 `dispatch/DRW-0021/build_drawing.py` 可复跑（同一份 block 重算签名 hash）。
