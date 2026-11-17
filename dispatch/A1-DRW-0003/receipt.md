# DRW-0003 rev17 收据（A①-6）

**STATUS: done**（全量套件缺口见 §7，不在本 worker 写边界）

## 1. 对象与哈希

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0003.md` |
| schema / revision | `codist/drawing@7` / `17` |
| 字节 sha256 / bytes | `68238c188f78613346fc4f42e271c4ef6dbd8a99d12862f4d4ecf6f584367cd0` / `77037` |
| drawing_hash | `3f0cdfaffeb411e793c2d1b5a02dd2470a3e62425743da5185937335cb4a43d5` |
| confirmation | by=supervisor，at=`2026-11-17T20:27:29+08:00`，capability_ref=`operator@2026-11-17T19:30+08:00:A1-continue-DRW-0003#milestone-override` |
| pin | PRD-0001 rev33 `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`；ARCH-0001 rev19 `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| 评审记录 | `reviews/DRW-0003.rev17.review.json`，`codist/review@2`，`pass-with-notes`，0 findings |

## 2. 8 条 findings

| # | 处置（详见 `report.md` §2） |
|---|---|
| F-01 | W-07 → `test_worker_is_refused_and_the_denial_is_recorded`（E_CAPABILITY + capability.denied） |
| F-02 | T03 C-01 六种情形行为证据 + malformed 的 `E_REVIEW_DEBT_SHAPE` + `fix`；C-03 码表/文档一致性 |
| F-03 | T07 C-04 → 整仓 `unittest discover -s tests -t .` |
| F-04 | T07 C-05 → e2e 前后账本条数/HEAD/文件哈希比较 + `verify --full` |
| F-05 | 页首与机器 `scope` 一致（REQ-56/AC-72） |
| F-06 | T01 `must_not` 收窄到“另造类型名/别名与自由文本枚举” |
| F-07 | W-05 真实业务缺口：缺 manual 记录 → confirm 2 + E_MILESTONE_NOT_READY + 无事件 |
| F-08 | 四模块 layer 对齐 ARCH rev19；EP-04 full；W-09 真实冻结门；删除 W-15 假边；W-11/W-13 接真实挂载点 |

## 3. 112 条清零

初始 `@7` 探针 112 条：`E_STEP_INTENT` 69、`E_DELIVERABLE_INDEX` 18、`E_WIRING_NO_NEGATIVE_CODE` 13、
`E_CREATED_COVERAGE` 7、`E_PRD_HASH_MISMATCH` 1、`E_ARCH_STALE` 1、`E_WIRING_UNREACHABLE` 1、
`W_WIRING_NEGATIVE_REUSED` 1、`E_PLACEHOLDER_MISSING` 1。
清零后结构：**26 步 / 24 交付物 / 13 wiring / 3 入口**；`check --stage list` pass。

## 4. 干跑

- `dispatch/DRW-0003/dry-run.md` 追加 rev17、r2、r3 与最终状态段；`confirmation.at` 晚于最终 mtime。
- 第二轮快速干跑 21 项 exit=0；`T02/C-04` 与 T07/C-01 同命令已首轮 0。
- T05/C-01 曾在外部测试滞后时 exit=1，外部修正后复跑 56 tests OK。
- C-06/C-07（副本）：exit 2，`ARCH-REV19-P2-02` P2 债未关闭；未写事件。
- C-08（副本，注册后 full 幂等）：exit 0。
- 详细输出：`dispatch/A1-DRW-0003/run/dryrun*/*.out`、`run/full/*.out`。

## 5. 评审轮次

| 轮 | 结论 | findings |
|---|---|---:|
| r1 | fail | 6 |
| r2 | fail | 4 |
| r3 | fail | 4 |
| r4 | fail | 3 |
| r5 | fail | 1 |
| **r6** | **pass-with-notes** | **0** |

六轮命令均为 `codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0003/codex-rN.md -`，进程 exit 0；
输出在 `dispatch/A1-DRW-0003/codex-r1..r6.md`。

## 6. 自检结果

| 命令 | exit | 证据 |
|---|---:|---|
| `drawing check --stage list drawings/DRW-0003.md` | 0 | `run/01-check-list.out` |
| `review check --type drawing --root .` | 0 | `run/02-review-check.out` |
| 副本 `drawing check --stage full drawings/DRW-0003.md` | 0 | `run/full/01-full.out` |
| 副本再跑 full（C-08） | 0 | `run/full/02-c08-idempotent.out` |
| C-05 账本比较 | 0 | `run/full/07-c05.out` |
| 全量 discover（未注册快照） | 1 | `run/03-unittest-all.out`（3018 tests / 14 failures） |
| 全量 discover（已注册副本） | 1 | `run/full/05-full-suite.out`（3018 tests / 20 failures） |

## 7. 缺口（不在本 worker 写边界）

- 全量套件未绿：未注册快照 14F，已注册副本 20F。直接相关的一条是
  `test_drawing_arch_pin.py::test_registered_drawings_stay_clean(drawing='DRW-0003')` 仍期望
  `codist/drawing@6`；@7 迁移后应为 `@7`。其余为 DRW-0001/0002 rev 漂移、decision/contract/plan/progress 等外部失败。
  测试文件不在本轮写边界，需督导在注册轮更新基线后复跑。
- C-06/C-07 被 `reviews/P2-DEBT.json` 的 `ARCH-REV19-P2-02`（P2）拦住；需关闭该债或走 override。
- 真账本由外部并发推进：seq260（DRW-0001 rev29）、seq261（督导注册 DRW-0003 rev17）、seq262（DRW-0001 rev30 override）。

## 8. 边界

- **没注册**：本 worker 没有运行真仓 `--stage full`；真账本 seq261 是督导注册的 rev17。
- **没 Git**：没有任何 git 写命令。
- **没碰账本**：本 worker 没有写 `ledger/`；C-05 在真仓 seq262 时点前后比较通过，260/262 是外部事件。
- 只写：`drawings/DRW-0003.md`、`dispatch/DRW-0003/dry-run.md`（只追加）、`dispatch/A1-DRW-0003/**`、
  `reviews/DRW-0003.rev17.review.json`；未写 `prd/`、`arch/`、`tests/`、其它图纸、债务 JSON。
