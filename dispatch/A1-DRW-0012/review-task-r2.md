# DRW-0012 rev2 自评审（r2，只读）

你是独立评审者，只读。**不要跑测试套件**，也不要修改任何文件。

这是本轮的**第 2 轮**。r1（`dispatch/A1-DRW-0012/codex-r1.md`）结论 `pass-with-notes`、
P0/P1/P2 = 0；之后我只改了两个**散文**字段（没有动任何命令、断言、交付物条目、wiring 边）：
T06/D-01 的 `shape` 里有一处指向不存在的「E2E-E1/E2E-E2 两级 e2e」的残留措辞，
T06/D-02（`tests/fixtures/close-cycle/` 覆盖项）的 `reason` 还写着「可重复验收路径是 C-04/C-05」，
与新写的 F-04 处置（C-04/C-05 是单次入口 e2e、可重复证据在 C-01）矛盾。两处都已改正。

请按四问重看**当前字节**，并特别确认：这两处改正没有把别处写坏（例如 F-04 的处置在三处
——`expect`、`expected`、D-01/D-02——是否同口径），以及 rev2 全文是否还有「指向不存在对象」
的说法。

## 被评对象（当前字节）

- `drawings/DRW-0012.md`：`codist/drawing@7`、`revision=2`、
  `drawing_hash=a33906cb8554030930432533839159dbc152bd96fced01dbdf06cb01907b00e4`、
  文件 sha256=`4da3d3350d91e4285eb3275215f3e9440d580f5d3effa273342025ddef71dc5c`、`75964` 字节。
- 上一版 rev1（`@6`，`reviews/DRW-0012.rev1.review.json` 判 fail：P1×3 / P2×2 / P3×1）。
  原文快照：`dispatch/A1-DRW-0012/DRW-0012.rev1.md`。
- 上游 pin：PRD `PRD-0001` rev33；ARCH `ARCH-0001` rev19（pin 值见机器块 `prd` / `architecture.arch`）。
- 规模：6 任务、19 步、5 入口、23 条 wiring、29 个交付物。

## 评审四问

1. **6 条 findings 是否真修**：F-01（23 条 `negative.error_code` + W-11～W-15 退出码 2）、
   F-02（`--of` 只接受上一版，0/2/9 都被 `E_REVISION_NOT_MONOTONIC` 拒，C-03 绑到
   `AmendRepairTest.test_wrong_of_is_refused` + `CommitAtomicityTest`）、F-03（T05/C-03 改指
   `SkipLedgerShapeTest`）、F-04（close/reopen 改判单次入口 e2e + 复位前置，可重复证据在 C-01）、
   F-05（提交合同按 ADR-009「产物 → 事件 → 索引」，失败分提交前/替换阶段两段）、
   F-06（W-16～W-20 编号回指自身）。
2. **`@7` 迁移是否只动该动的**：19 步三件套、29 个交付物索引、3 个既有测试/夹具覆盖、
   六层按 ARCH rev19、EP-03/EP-04 重指 DRW-0004 rev6 + `resolution_by`、PRD/ARCH 重钉。
   有没有删交付物/断言/AC/步骤/wiring 边或改判定口径？
3. **证据能否复跑**：`dispatch/DRW-0012/dry-run.md` 的 `## rev2 干跑`（19 步 + 23 条负例实测 +
   G-1…G-8）；`dispatch/A1-DRW-0012/run/dryrun/summary.json`、`run/dryrun/*.out`、
   `run/negatives/*.out`、`run/negatives/*.code.txt`、`run/dryrun/second-acceptance.out`。
   命令与退出码是否与图纸里的 C-xx / W-xx 对得上？`drawing_hash` 前 8 位 `a33906cb` 是否在记录里？
4. **有没有顺手改别的**：只写过 `drawings/DRW-0012.md`、`dispatch/DRW-0012/dry-run.md`、
   `dispatch/A1-DRW-0012/**`、`reviews/DRW-0012.rev2.review.json`（评审后落盘）。
   `src/`、`prd/`、`arch/`、`ledger/`、`tests/`、其它图纸、债务 JSON、`docs/PROGRESS.md` 未改
   （见 `dispatch/A1-DRW-0012/run/git-status.out`）。

## 已知事实（不要当 finding，除非你证明它写错了）

1. `E_PAYLOAD_SCHEMA`（payload 形状码，外层是 `E_SEGMENT_TAMPERED`）与 `E_INPUT`（check 读不到
   文件）这两个真码没有进 `code_registry.KNOWN_REJECT_CODES`；`negative.error_code` 只能写已登记码，
   所以 W-10/W-20 绑 `E_SEGMENT_TAMPERED`，真码写在 `negative_case` 与 `receipt.md`。
   并入码表要改 `src/codist/*`，不在本轮写权内。
2. 本 CLI 的用法错误是**退 3 且无 `E_*` 码**（argparse → ValueError → 3），不是「2 + E_USAGE」，
   所以入口边用行为负例而不是 `--bogus`。
3. **F-04 的硬约束**：EP-03/EP-04 是引用入口，`e2e.cmd` 必须与被引用入口 invoke 同签名
   （否则 `E_E2E_MISMATCH`；换测试命令会留 `W_E2E_COVERS_DECLARED`，就不是 0 finding），
   而 `E_INTEGRATION_NOT_LAST` 又要求 T06 的 steps 逐字含这两条 `e2e.cmd`。两者叠加后
   T06 必然含那两条裸 CLI 命令，它们对持久夹具只能单次跑；处置就是 C-04/C-05 的复位前置 +
   C-01 的临时根等价证据，两轮对照实测在 `run/dryrun/second-acceptance.out`。
4. M3 已收口、实现已存在：19 步都是当前可复跑的验收命令（`intent=green`），没有把历史红灯
   伪装成现在的红灯。
5. W-01/W-04 与 W-16/W-17 复用同一条负例命令，已在 `negative_case` 用「同一条命令」写明原因。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```

每条 finding 写：位置、问题、为什么是问题、具体改法。只报你能用手上的文件证明的事。
