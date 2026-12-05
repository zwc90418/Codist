# DRW-0013 rev2 自评审 r2（只读，复核 r1 的 2 P2 + 2 notes）

你是同一独立评审者。r1（`dispatch/A1-DRW-0013/codex-r1.md`）结论 `fail`，P0=0 / P1=0 / P2=2，
另有 2 条 notes。作者已按你的具体改法修了 4 处。本轮**只复核这 4 处是否真闭合、有没有引入新问题**；
不要跑测试套件，不要改文件，不要探索与这 4 处无关的内容。10 分钟内给结论。

> 执行约束：不要用 node / heredoc / `ConvertFrom-Json` 解析机器块；直接 `Get-Content` / `rg` 读文本。
> 机器块可解析性已由 `drawing check --stage list` 证明（当前只剩 `E_PLACEHOLDER_MISSING`）。

## 被评对象（最终字节）

- `drawings/DRW-0013.md`：`codist/drawing@7`、`revision=2`、
  `drawing_hash=a695503e20de18b40da07b14cfd9d5b49c357e5f7065572b42ad9be71ba2f4c9`（前 8 位 `a695503e`）、
  文件 sha256=`4e29c3dc0fec54caa8dcf43679d3a0429b4bcac757e35c88ee6eb2e4db76d03e`、`93209` 字节。
- 干跑：`dispatch/DRW-0013/dry-run.md` 的 `## rev2 干跑`（29 步 + 20 条负例 + G-1…G-8）。

## 只复核这 4 处

1. **r1-P2-1（F2 报告口径）**：图纸 §2.1（约 L79–L86）与干跑 G-2 现在是否已把三种退出面分开：
   - 没有记录时的原子性候选与近重复 → `review.pending[]` + 退 0；
   - 合法记录里的 `new_req`/`merge` 待兑现 → pending + 退 0；
   - **提供的**记录缺结论、差异处置不合法 → 输入坏退 2（并点名 W-08/W-09/W-15 的 CLI 负例）。
   请对照 `src/codist/evaluate.py` 的 `_record_findings`（findings → InputError）与 `_pending` 分支，
   确认不再有“差异未按闭集处置一律进 pending、退 0”这类过度承诺。
2. **r1-P2-2（W-20 接线）**：`architecture.wiring[19]`（W-20）现在是否绑定
   `dispatch/A1-DRW-0013/tools/probe_w20.py` 的 entry / disconnected 两个模式；该脚本是否真的走
   `drawing.check_file → check_milestone → review_gate`，entry 模式命中 `E_DECISION_MISSING`，
   disconnected 模式把 `review_gate` 进程内置为 no-op 后该码消失。原始输出见
   `dispatch/A1-DRW-0013/run/negatives/W-20.entry.out` 与 `W-20.disconnected.out`。
   请只读 `probe_w20.py` 与 `src/codist/drawing.py::check_file` / `src/codist/prd_revision.py::check_milestone`
   的调用链，确认它不是直接调 `review_gate`。
3. **r1-note-1（第五问证据）**：`dispatch/A1-DRW-0013/run/git-status.out` 现在存在，是否如实列出
   3 个 allowed 变更/未跟踪路径 + 其它任务/督导的路径 + 账本 seq271 的 at/scope；是否没有把
   无法归因的其它未跟踪文件说成 worker 写的。
4. **r1-note-2（残留文本）**：W-13 的 `negative_case` 是否已改指 `T03/C-01`；T04/D-02 的 `shape`
   是否已从 `ARCH rev3` 改为 `ARCH rev19`（全图不再有 `ARCH rev3` 残留）。

## 已知事实（不要当 finding）

1. 本轮不改 `src/` / `tests/`；F2 的分类以 `evaluate.py` 现有分支为准。
2. W-06/W-07 是 unittest 型负例（`expect_exit: 0` 是测试通过）；抽掉目标调用后变红的直证在
   `run/negatives/W-06.removal-red.out`。
3. F3 的独立 PRD 评审绑定 rev17（唯一一份真正的独立评审），并明确限定本图 8 REQ/8 AC 在 rev17 与
   rev33 上逐字相同；不声称 rev18+ 新增 REQ 已评审。
4. 29 步全绿是 M3 已收口的事实；红/绿过程在 rev1 施工收据与干跑前半段。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```

每条 finding 写：位置、问题、为什么是问题、具体改法。只报你能用手上的文件/命令证明的事。
