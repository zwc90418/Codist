# DRW-0001 rev29 自评审（r2 复审，只读）

这是对 r1（`dispatch/A1-DRW-0001/codex-r1.md`）的**复审**。仍然是只读：不要跑测试套件，不要改任何文件。

## r1 的三条 finding 怎么处置了

1. **P1「rev29 没有 review 记录」**：`reviews/DRW-0001.rev29.review.json` 已落盘（`codist/review@2`，
   `artifact.sha256=9b35923f01c3dcab5a4ad34c505733477e75217bde2bcdf76fb0f785291d0cbe`、`bytes_len=194714`，
   pins=PRD rev33 / ARCH rev19，coverage=10 REQ + 11 AC + 7 tasks，`exits` 记 r1/r2 两条 codex 调用）。
   复核命令（只读）：`py -m codist.review check --type drawing --root .` → `records=ok`，exit 0；
   `py -m codist.drawing check --stage list drawings/DRW-0001.md` → exit 0（只剩 2 条
   `W_ORDER_DECLARED_ONLY`，已在图纸 rev29 段与 `blocked.md` 说明）。
2. **P2「04-full-copy.out 缺命令与退出码」**：已重跑并整份重写，
   `dispatch/A1-DRW-0001/run/04-full-copy.out` 现在以 `$ cd …` / `$ set PYTHONPATH=src` / 命令 /
   `[exit 0] [0.5s]` 开头，后接完整 stdout/stderr。
3. **P2「干跑里 `expect=0` 实测 1/2、PROGRESS 过期不能全归因于未注册」**：
   - `dispatch/DRW-0001/dry-run.md` 末尾追加了 `### rev29 复跑补记`：T04 C-04 / T03 C-05 /
     T06 C-02 / T03 C-12 在评审记录与 `docs/PROGRESS.md` 落盘后**复跑为 0**，逐条给了 cmd 与前后退出码；
   - 剩下的红（7 条全量 discover + `test_cli_exit`/`test_plan_segments` 子用例 + `test_revision_rewritten`）
     单列成「注册后由督导复跑」表，逐条给命令与原因，并写明复跑顺序
     （`--stage full` 注册 → `plan --write` → 逐条复跑）。

## 请只判这几件事

1. 上面三条是否真的闭合（能用手上的文件/只读命令推翻吗？）。
2. 6 条 findings（F-01…F-06）的修法是否成立、`@7` 迁移有没有顺手改别的。
3. 有没有**新的 P0/P1/P2**：只报能用文件或只读命令证明的。

## 已知且已登记的「不在本轮闭环」事实（除非你证明写错，否则不算 finding）

- 全量套件要等 rev29 注册（`ownership._latest_blocks` 的「registry 最新版 == 当前文件 revision」口径）
  才可能绿；这一条已进 `blocked.md` 阻断 1 与「注册后由督导复跑」表。
- `E_DSH_*` 四个码不在 `code_registry.KNOWN_REJECT_CODES`，所以 DSH 四跳负例用参数守卫（`E_USAGE`），
  真码由 T07 的 expected 与 T03 C-27 证明；这是登记给督导的码表缺口。
- 工作区里有并行 A① worker 的改动（`drawings/DRW-0003.md` 等），不属本 worker。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```
