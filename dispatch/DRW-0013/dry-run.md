# DRW-0013 干跑记录（rev1）

- 图纸：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1，M3）。
- 本稿标识：`rev1`，`drawing_hash` 前 8 位 `8af71ea8`（完整值见候选文件与报告）。
- 干跑方式：把候选交给没有出图上下文的只读复核者（子代理，未参与起草），只读不实现、不跑命令、
  不改任何文件；回报“任务边界 → 判据映射 → 缺口”。复核者静态核对了 PRD/ARCH pin、AC verify
  目标是否存在、`created` 路径是否已存在。
- 结论：骨架成立（7 个任务、6 个入口、19 条 wiring；8 条 machine 断言逐条绑到本任务真实
  `steps[].run.id` 且都在 `done_when.evidence` 里）。复核同时给出 8 条缺口，逐条处置见下。

## 1 复核者确认成立的部分

1. PRD pin（`PRD-0001` rev17 `fbf19548…`）与 ARCH pin（`ARCH-0001` rev3 `42e3bd4f…`）与 registry 一致；
   5 个模块的组件/层都在 ARCH rev3 里。
2. 8 条 AC 的 verify 目标文件都不存在，所以 `check --stage list` 只剩 8 条 `E_AC_UNREACHABLE`；
   `--no-strict` 只跳过这一段（`src/codist/drawing.py` 的严格门），与图首说明一致。
3. `docs/capability-baseline.json`、`src/codist/evaluate.py`、`reviews/PRD-0001.rev17.review.json`、
   `dispatch/DRW-0013/` 都还不存在，可以作 `created`。
4. T03 / T06 的边界与入口清楚；T07 的 14 步覆盖 6 个入口 e2e 与 8 条 AC。

## 2 缺口

1. W-01…W-07 的 negative 是用法错（`--stage bogus` / `--bogus`），断线也照样退同样的码，证明不了接线。
2. T02 的 authority 符号 `impact_report` / `scan_impact` 在现有 `prd_revision.py` 里不存在，图里没写
   “新增符号”还是“扩 `changed_refs`”，也没写既有三改动语义怎么保全。
3. T02 的 C-02 写“夹具根上 exit 0”，但夹具里放了 scope 命中的图时 `scan` 必然退 2，两处对不上。
4. T04 的坏记录路径不存在（声明了 `bad/`，negative 却写父目录的 `record-incomplete.json`）。
5. “注册被拒”的证据落在 `codist.evaluate` 上，而 REQ-68 明说评估器不是门禁；图里没写清两码事。
6. 能力基线与真实码表/子命令没有对账步骤，`inventory` 从哪来也没写，基线可被随手加条目洗掉。
7. 同图内多任务共写一个模块（`checklist` / `evaluate` / `arch_review` / `prd_duplicates`）的写权口径没写。
8. T07 的收据只有 `.json`，缺同批的人类可读 `.md` 与独立评审收据路径，X-07 无处可核。

## 3 处置

| # | 处置 |
|---|---|
| 1 | 改图：W-01…W-07 换成语义负例（`capability-trace/bad` 未认领能力、`prd-revision-impact/bad` 命中图、`evaluate/bad` 缺必需输入），都期望 2；用法错不再当接线证据 |
| 2 | 改图：D-01 写明新增 `impact_report(old,new)` 与 `scan_impact`，既有 `changed_refs` 原义一字不动；T02 增 C-03 跑 `tests.test_prd_revision` 作回归 |
| 3 | 改图：根夹具只放不命中/只改措辞的图（exit 0），命中图移进 `bad/` 子根并作为 W-03/W-04 的负例（exit 2） |
| 4 | 改图：坏记录统一放 `tests/fixtures/prd-review/bad/record.json`，EP-04 与 W-08…W-12 的 negative 全部改到该路径 |
| 5 | 改图：§2.1 与 §4 写明“记录形状坏 = 输入坏 = 2；评估器只报不改；注册拒绝的证据是 AC-97/98/99/100 直接调 `checklist.check`”；W-08…W-19 的 negative 只声称证明 validator 会拒 |
| 6 | 改图：D-02/D-03/§4 写明 inventory 权威来源（`DRAWING_CODES` + `CODES` + 各 CLI 的 subparsers/开关只读枚举），C-01 增“基线集合 == 当前枚举集合”断言 |
| 7 | 改图：§1 增写权口径——`authority_of` 只作引用，写权按 `task_modules` 判；同图多任务共写一模块以各自声明的符号为界，`handover.to_task` 只表达收口后承接 |
| 8 | 改图：T07 增 `reviews/PRD-0001.rev17.review.md` 与 `dispatch/DRW-0013/T07/codex-review.md` 两个交付物与 `created`，X-07 点名这两个路径 |

以上 8 条已全部落进候选（当前 `drawing_hash` 前 8 位 `8af71ea8`）。干跑之后复跑：

- `{python} -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root . --no-strict` → exit 0 / pass
- 同命令去掉 `--no-strict` → 只剩 8 条 `E_AC_UNREACHABLE`（八个测试文件要等 B5）
- `{python} -m codist.drawing audit …` → 同样只有这 8 条（注册态门不在体检范围）
